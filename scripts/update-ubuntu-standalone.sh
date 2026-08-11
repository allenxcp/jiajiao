#!/bin/bash
set -e

# =============================================================================
# 家教平台 - 单服务器代码更新脚本
# 适用场景：已通过 init-ubuntu-standalone.sh 完成首次部署
# 功能：更新代码 → 备份数据 → 重建镜像 → 执行迁移 → 重启服务
# 注意：本脚本会保留 /opt/jiajiao-data/ 和 /opt/jiajiao-media/ 中的数据
# =============================================================================

PROJECT_DIR="/opt/jiajiao"
DATA_DIR="/opt/jiajiao-data"
MEDIA_DIR="/opt/jiajiao-media"
BACKUP_DIR="${DATA_DIR}/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p "${DATA_DIR}/logs"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

if [ "$EUID" -ne 0 ]; then
    log_error "请使用 root 用户运行本脚本"
    exit 1
fi

cd "${PROJECT_DIR}"

# =============================================================================
# 1. 确认已上传新代码
# =============================================================================
log_info "确认代码更新..."
log_warn "请确保已将新代码上传到 ${PROJECT_DIR} 并覆盖旧代码"
log_warn "注意：本脚本会保留 ${DATA_DIR} 和 ${MEDIA_DIR}，不会覆盖服务器数据"
read -rp "确认已手动更新代码并继续？[y/N] " confirm
if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
    log_info "已取消更新"
    exit 0
fi

# =============================================================================
# 2. 更新前自动备份
# =============================================================================
log_info "更新前自动备份数据库和媒体文件..."
mkdir -p "${BACKUP_DIR}"

sqlite3 "${DATA_DIR}/db.sqlite3" ".backup '${BACKUP_DIR}/pre_update_${TIMESTAMP}.sqlite3'"
tar czf "${BACKUP_DIR}/pre_update_media_${TIMESTAMP}.tar.gz" -C /opt jiajiao-media

log_info "备份完成："
echo "  数据库：${BACKUP_DIR}/pre_update_${TIMESTAMP}.sqlite3"
echo "  媒体文件：${BACKUP_DIR}/pre_update_media_${TIMESTAMP}.tar.gz"

# =============================================================================
# 3. 重建并更新容器
# =============================================================================
log_info "重新构建镜像（串行构建以降低内存占用）..."
cd "${PROJECT_DIR}/docker"
docker compose -f docker-compose.standalone.yml build --no-cache backend
docker compose -f docker-compose.standalone.yml build --no-cache frontend
docker compose -f docker-compose.standalone.yml build --no-cache admin

log_info "启动更新后的服务..."
docker compose -f docker-compose.standalone.yml up -d

log_info "等待服务初始化..."
sleep 10

# =============================================================================
# 4. 数据库迁移与静态文件
# =============================================================================
log_info "检查并执行数据库迁移..."
docker compose -f docker-compose.standalone.yml exec -T backend python manage.py migrate --noinput

log_info "重新收集静态文件..."
docker compose -f docker-compose.standalone.yml exec -T backend python manage.py collectstatic --noinput --clear

# =============================================================================
# 5. 清理旧镜像与重启
# =============================================================================
log_info "清理旧镜像..."
docker image prune -af --filter "until=168h" || true

log_info "重启服务确保配置生效..."
docker compose -f docker-compose.standalone.yml restart

# =============================================================================
# 6. 健康检查
# =============================================================================
log_info "执行健康检查..."
sleep 5
if curl -fsS http://localhost/api/v1/health/ > /dev/null 2>&1 || curl -fsS http://localhost/api/im/health/ > /dev/null 2>&1; then
    log_info "健康检查通过，更新完成！"
else
    log_warn "健康检查未通过，请手动查看日志："
    log_warn "  docker compose -f docker-compose.standalone.yml logs -f backend"
fi

echo ""
echo "============================================================================="
echo "  更新完成"
echo "  服务器数据已保留："
echo "    数据库：${DATA_DIR}/db.sqlite3"
echo "    媒体文件：${MEDIA_DIR}/"
echo ""
echo "  如更新后异常，可使用以下命令回滚数据库："
echo "    cp ${BACKUP_DIR}/pre_update_${TIMESTAMP}.sqlite3 ${DATA_DIR}/db.sqlite3"
echo "    cd ${PROJECT_DIR}/docker"
echo "    docker compose -f docker-compose.standalone.yml restart backend"
echo "============================================================================="
