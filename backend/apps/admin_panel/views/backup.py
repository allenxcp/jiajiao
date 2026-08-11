import hashlib
import io
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.http import FileResponse, HttpResponse
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.views import APIView

from common.utils.permissions import IsAdmin
from common.utils.response import api_response, api_error


logger = logging.getLogger('apps')

BACKUP_DIR = Path(settings.BASE_DIR) / 'backups'
DB_PATH = Path(settings.BASE_DIR) / 'db.sqlite3'


def _ensure_backup_dir():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def _calc_sha256(path: Path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def _backup_filename():
    return f"db_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sqlite3"


def _read_source_from_meta(path: Path):
    meta_path = path.with_suffix(path.suffix + '.meta.json')
    if meta_path.exists():
        try:
            return json.loads(meta_path.read_text(encoding='utf-8')).get('source')
        except Exception:
            pass
    return None


def _file_info(path: Path):
    stat = path.stat()
    name = path.name
    source = _read_source_from_meta(path)
    if not source:
        if name.startswith('db_backup_'):
            source = '本地创建'
        elif name.startswith('db_auto_before_restore_'):
            source = '恢复前自动备份'
        elif name.startswith('uploaded_'):
            source = '本地上传'
        elif name.startswith('db_before_clear_'):
            source = '清空数据前自动备份'
        else:
            source = '未知'
    return {
        'name': name,
        'size': stat.st_size,
        'created_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
        'source': source,
    }


class BackupListView(APIView):
    """列出所有数据库备份"""
    permission_classes = [IsAdmin]

    def get(self, request):
        try:
            _ensure_backup_dir()
            items = []
            for f in sorted(BACKUP_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
                if f.is_file() and f.suffix == '.sqlite3':
                    items.append(_file_info(f))
            logger.info(f'[backup] 管理员 {request.user.username} 查询备份列表，共 {len(items)} 个')
            return api_response({'items': items})
        except Exception as e:
            logger.error(f'[backup] 查询备份列表失败: {e}')
            return api_error(f'查询备份列表失败: {e}')


class BackupCreateView(APIView):
    """创建数据库备份"""
    permission_classes = [IsAdmin]

    def post(self, request):
        if not DB_PATH.exists():
            logger.error(f'[backup] 数据库文件不存在: {DB_PATH}')
            return api_error('数据库文件不存在')

        _ensure_backup_dir()
        backup_path = BACKUP_DIR / _backup_filename()
        source_size = DB_PATH.stat().st_size
        start_at = datetime.now()

        try:
            # 关闭当前连接的 sqlite3 句柄，保证文件副本完整
            connection.close()
            shutil.copy2(DB_PATH, backup_path)
            duration_ms = int((datetime.now() - start_at).total_seconds() * 1000)
            info = _file_info(backup_path)
            logger.info(
                f'[backup] 管理员 {request.user.username} 创建备份成功: {info["name"]}, '
                f'源大小 {source_size} bytes, 备份大小 {info["size"]} bytes, 耗时 {duration_ms}ms'
            )
            return api_response({
                **info,
                'source_db': str(DB_PATH),
                'source_size': source_size,
                'duration_ms': duration_ms,
            })
        except Exception as e:
            logger.error(f'[backup] 创建备份失败: {e}')
            return api_error(f'创建备份失败: {e}')


class BackupDownloadView(APIView):
    """下载数据库备份（打包为 zip，内含 sqlite3 文件和 sha256 描述 json）"""
    permission_classes = [IsAdmin]

    def get(self, request, filename):
        target = BACKUP_DIR / filename
        if not target.exists() or not target.is_file():
            return api_error('备份文件不存在')
        try:
            logger.info(f'[backup] 管理员 {request.user.username} 下载备份: {filename}')
            sha256 = _calc_sha256(target)
            manifest = {
                'filename': target.name,
                'sha256': sha256,
                'size': target.stat().st_size,
                'created_at': datetime.fromtimestamp(target.stat().st_mtime).isoformat(),
            }

            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
                zf.write(target, arcname=target.name)
                zf.writestr(f'{target.stem}.sha256.json', json.dumps(manifest, ensure_ascii=False, indent=2))
            zip_buffer.seek(0)

            response = HttpResponse(zip_buffer.read(), content_type='application/zip')
            response['Content-Disposition'] = f'attachment; filename="{target.stem}.zip"'
            return response
        except Exception as e:
            logger.error(f'[backup] 下载备份失败 {filename}: {e}')
            return api_error(f'下载备份失败: {e}')


class BackupDeleteView(APIView):
    """删除数据库备份"""
    permission_classes = [IsAdmin]

    def post(self, request, filename):
        target = BACKUP_DIR / filename
        if not target.exists() or not target.is_file():
            return api_error('备份文件不存在')
        try:
            target.unlink()
            meta_path = target.with_suffix(target.suffix + '.meta.json')
            if meta_path.exists():
                meta_path.unlink()
            logger.info(f'[backup] 管理员 {request.user.username} 删除备份: {filename}')
            return api_response({'message': '删除成功', 'deleted': filename})
        except Exception as e:
            logger.error(f'[backup] 删除备份失败 {filename}: {e}')
            return api_error(f'删除备份失败: {e}')


class BackupRenameView(APIView):
    """重命名数据库备份"""
    permission_classes = [IsAdmin]

    def post(self, request, filename):
        target = BACKUP_DIR / filename
        if not target.exists() or not target.is_file():
            return api_error('备份文件不存在')

        new_name = request.data.get('new_name', '').strip()
        if not new_name:
            return api_error('新文件名不能为空')
        if not new_name.endswith('.sqlite3'):
            new_name += '.sqlite3'
        if '/' in new_name or '\\' in new_name or '..' in new_name:
            return api_error('新文件名包含非法字符')

        dest = BACKUP_DIR / new_name
        if dest.exists():
            return api_error('目标文件已存在')

        try:
            target.rename(dest)
            meta_path = target.with_suffix(target.suffix + '.meta.json')
            if meta_path.exists():
                meta_path.rename(dest.with_suffix(dest.suffix + '.meta.json'))
            logger.info(f'[backup] 管理员 {request.user.username} 重命名备份: {filename} -> {new_name}')
            return api_response({
                'message': '重命名成功',
                'old_name': filename,
                'new_name': new_name,
            })
        except Exception as e:
            logger.error(f'[backup] 重命名备份失败 {filename}: {e}')
            return api_error(f'重命名失败: {e}')


class BackupUploadView(APIView):
    """上传数据库备份文件（接收 zip 包，内含 sqlite3 文件和 sha256 描述 json）"""
    permission_classes = [IsAdmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded = request.FILES.get('file')
        if not uploaded:
            return api_error('请选择要上传的文件')

        original_name = uploaded.name.strip()
        if not original_name.lower().endswith('.zip'):
            return api_error('请上传由本系统导出的 .zip 备份包')

        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                zip_path = tmp_path / 'upload.zip'
                with open(zip_path, 'wb+') as f:
                    for chunk in uploaded.chunks():
                        f.write(chunk)

                # 解压
                with zipfile.ZipFile(zip_path, 'r') as zf:
                    zf.extractall(tmp_path)

                # 查找 sqlite3 文件和 json 描述文件
                sqlite_files = list(tmp_path.glob('*.sqlite3'))
                json_files = list(tmp_path.glob('*.sha256.json'))
                if not sqlite_files:
                    return api_error('zip 包中未找到 .sqlite3 数据库文件')
                if len(sqlite_files) > 1:
                    return api_error('zip 包中只能包含一个 .sqlite3 文件')
                if not json_files:
                    return api_error('zip 包中未找到 .sha256.json 校验文件')

                sqlite_path = sqlite_files[0]
                manifest = json.loads(json_files[0].read_text(encoding='utf-8'))
                expected_sha256 = manifest.get('sha256', '')
                if not expected_sha256:
                    return api_error('校验文件中缺少 sha256 值')

                # 校验 sha256
                actual_sha256 = _calc_sha256(sqlite_path)
                if actual_sha256.lower() != expected_sha256.lower():
                    logger.error(
                        f'[backup] 上传备份 sha256 校验失败: 期望 {expected_sha256}, 实际 {actual_sha256}'
                    )
                    return api_error('sha256 校验失败，文件可能已损坏或被篡改')

                # 保留压缩包内 sqlite3 文件的原始文件名，便于识别
                original_sqlite_name = sqlite_path.name
                _ensure_backup_dir()
                dest = BACKUP_DIR / original_sqlite_name
                if dest.exists():
                    stem = original_sqlite_name.removesuffix('.sqlite3').removesuffix('.SQLite3')
                    dest = BACKUP_DIR / f"{stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sqlite3"

                shutil.copy2(sqlite_path, dest)
                # 写入来源元数据，避免依赖文件名前缀识别来源
                meta_path = dest.with_suffix(dest.suffix + '.meta.json')
                meta_path.write_text(
                    json.dumps({'source': '本地上传'}, ensure_ascii=False, indent=2),
                    encoding='utf-8'
                )
                logger.info(
                    f'[backup] 管理员 {request.user.username} 上传备份成功: {dest.name}, '
                    f'大小 {dest.stat().st_size} bytes, sha256 {actual_sha256}'
                )
                return api_response({
                    'message': '上传成功',
                    'name': dest.name,
                    'size': dest.stat().st_size,
                    'created_at': datetime.fromtimestamp(dest.stat().st_mtime).isoformat(),
                })
        except Exception as e:
            logger.error(f'[backup] 上传备份失败: {e}')
            return api_error(f'上传失败: {e}')


class BackupRestoreView(APIView):
    """用指定备份恢复数据库"""
    permission_classes = [IsAdmin]

    def post(self, request, filename):
        target = BACKUP_DIR / filename
        if not target.exists() or not target.is_file():
            return api_error('备份文件不存在')

        _ensure_backup_dir()
        # 先对当前数据库做一次自动备份，防止误操作无法回滚
        auto_bak = BACKUP_DIR / f"db_auto_before_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sqlite3"
        start_at = datetime.now()

        try:
            connection.close()
            if DB_PATH.exists():
                shutil.copy2(DB_PATH, auto_bak)
            shutil.copy2(target, DB_PATH)
            duration_ms = int((datetime.now() - start_at).total_seconds() * 1000)
            logger.info(
                f'[backup] 管理员 {request.user.username} 恢复数据库成功: 使用 {filename}, '
                f'自动备份 {auto_bak.name}, 耗时 {duration_ms}ms'
            )

            # 触发后端服务自动重启，使新数据库生效
            restarted = False
            try:
                restart_script = Path(settings.BASE_DIR) / 'restart_service.py'
                if restart_script.exists():
                    subprocess.Popen(
                        [sys.executable, str(restart_script), '--pid', str(os.getpid())],
                        creationflags=subprocess.CREATE_NEW_CONSOLE,
                    )
                    restarted = True
                    logger.info('[backup] 已触发后端服务自动重启')
            except Exception as e:
                logger.error(f'[backup] 触发自动重启失败: {e}')

            return api_response({
                'message': '恢复成功',
                'restored_from': filename,
                'auto_backup': auto_bak.name,
                'duration_ms': duration_ms,
                'restarted': restarted,
                'notice': '数据库文件已替换，后端服务正在自动重启，请稍等几秒后刷新页面。' if restarted else '数据库文件已替换，请刷新页面或重启服务以使新数据生效。'
            })
        except Exception as e:
            logger.error(f'[backup] 恢复数据库失败 {filename}: {e}')
            return api_error(f'恢复失败: {e}')


class DatabaseUpgradeView(APIView):
    """执行数据库升级（migrate）"""
    permission_classes = [IsAdmin]

    def post(self, request):
        manage_py = Path(settings.BASE_DIR) / 'manage.py'
        if not manage_py.exists():
            return api_error('未找到 manage.py')

        logger.info(f'[backup] 管理员 {request.user.username} 开始执行数据库升级')
        try:
            result = subprocess.run(
                ['python', str(manage_py), 'migrate', '--noinput'],
                cwd=str(settings.BASE_DIR),
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            logger.error('[backup] 升级执行超时')
            return api_error('升级执行超时')
        except Exception as e:
            logger.error(f'[backup] 升级失败: {e}')
            return api_error(f'升级失败: {e}')

        if result.returncode == 0:
            logger.info('[backup] 数据库升级成功')
        else:
            logger.error(f'[backup] 数据库升级失败: {result.stderr}')

        return api_response({
            'success': result.returncode == 0,
            'returncode': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
        })
