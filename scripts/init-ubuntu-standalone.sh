#!/bin/bash
set -e

# =============================================================================
# 家教平台 - 单服务器初始化部署脚本
# 适用场景：首次部署，把本地代码 + 数据库 + 媒体文件完整同步到服务器
# 注意：执行前请确保已用 scp -r 把整个项目上传到服务器 /opt/jiajiao
# =============================================================================

PROJECT_NAME="jiajiao"
PROJECT_DIR="/opt/${PROJECT_NAME}"
DATA_DIR="/opt/${PROJECT_NAME}-data"
MEDIA_DIR="/opt/${PROJECT_NAME}-media"
DOMAIN="gaudiedu.com"
DOMAIN_WWW="www.gaudiedu.com"
DEFAULT_EMAIL="xcp119@163.com"

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# =============================================================================
# 0. 前置检查
# =============================================================================
log_info "检查操作系统..."
if [ ! -f /etc/os-release ]; then
    log_error "无法识别操作系统，本脚本仅支持 Ubuntu 22.04"
    exit 1
fi

source /etc/os-release
if [[ "$ID" != "ubuntu" || "$VERSION_ID" != "22.04" ]]; then
    log_error "当前系统为 ${ID} ${VERSION_ID}，本脚本仅支持 Ubuntu 22.04"
    exit 1
fi

if [ "$EUID" -ne 0 ]; then
    log_error "请使用 root 用户运行本脚本"
    exit 1
fi

log_info "系统检查通过：Ubuntu 22.04"

# =============================================================================
# 1. 使用默认配置
# =============================================================================
log_info "使用默认部署参数..."
EMAIL="xcp119@163.com"
SECRET_KEY=$(openssl rand -base64 48 | tr -d '=+/')
log_info "已自动生成 Django SECRET_KEY"

echo "  域名: ${DOMAIN} / ${DOMAIN_WWW}"
echo "  邮箱: ${EMAIL}"

# =============================================================================
# 2. 系统优化（轻量服务器友好）
# =============================================================================
log_info "优化系统参数..."

timedatectl set-timezone Asia/Shanghai || true

MEM_MB=$(free -m | awk '/^Mem:/{print $2}')
if [ "$MEM_MB" -lt 2048 ] && [ ! -f /swapfile ]; then
    log_warn "内存不足 2G，创建 2G SWAP 文件..."
    fallocate -l 2G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=2048
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

cat >> /etc/sysctl.conf << 'EOF'
vm.swappiness=10
vm.overcommit_memory=1
net.core.somaxconn=65535
fs.file-max=2097152
EOF
sysctl -p || true

# =============================================================================
# 3. 安装 Docker 与 Docker Compose
# =============================================================================
log_info "检查并安装 Docker..."
if ! command -v docker &> /dev/null; then
    apt-get update
    apt-get install -y ca-certificates curl gnupg lsb-release
    mkdir -p /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" > /etc/apt/sources.list.d/docker.list
    apt-get update
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
    systemctl enable docker
    systemctl start docker
else
    log_info "Docker 已安装"
fi

if ! docker compose version &> /dev/null; then
    log_error "Docker Compose Plugin 未安装"
    exit 1
fi

mkdir -p /etc/docker
cat > /etc/docker/daemon.json << 'EOF'
{
  "registry-mirrors": [
    "https://registry.cn-hangzhou.aliyuncs.com",
    "https://docker.mirrors.ustc.edu.cn",
    "https://hub-mirror.c.163.com"
  ],
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "50m",
    "max-file": "3"
  }
}
EOF
systemctl restart docker

# =============================================================================
# 4. 准备项目文件与数据目录
# =============================================================================
log_info "准备项目目录 ${PROJECT_DIR}..."
mkdir -p "${PROJECT_DIR}"

if [ ! -f "${PROJECT_DIR}/docker/docker-compose.standalone.yml" ]; then
    log_error "未找到项目文件，请先将整个项目上传到 ${PROJECT_DIR}"
    exit 1
fi

cd "${PROJECT_DIR}"

# 创建独立的数据目录（与代码分离，避免更新时被覆盖）
log_info "创建数据目录 ${DATA_DIR} 和 ${MEDIA_DIR}..."
mkdir -p "${DATA_DIR}/backups"
mkdir -p "${DATA_DIR}/logs"
mkdir -p "${MEDIA_DIR}"

# =============================================================================
# 5. 生成环境配置文件
# =============================================================================
log_info "生成环境配置文件..."
cat > "${PROJECT_DIR}/docker/.env" << EOF
SECRET_KEY=${SECRET_KEY}
DEBUG=False
ALLOWED_HOSTS=${DOMAIN},${DOMAIN_WWW}
CORS_ALLOWED_ORIGINS=https://${DOMAIN},https://${DOMAIN_WWW}
REDIS_URL=redis://redis:6379/0
DJANGO_SETTINGS_MODULE=config.settings.standalone
EOF

# =============================================================================
# 6. 清理旧环境并构建新镜像
# =============================================================================
log_warn "本脚本为初始化部署，将清理服务器上旧的容器、镜像和数据。"
read -rp "确认继续？[y/N] " confirm
if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
    log_info "已取消部署"
    exit 0
fi

cd "${PROJECT_DIR}/docker"

log_info "1. 停止正在运行的容器..."
docker compose -f docker-compose.standalone.yml down --remove-orphans || true

log_info "2. 删除旧的构建镜像..."
docker compose -f docker-compose.standalone.yml down --rmi all --remove-orphans || true

log_info "3. 删除未构建成功的悬空镜像..."
docker image prune -f || true

log_info "4. 清理旧的 Docker 数据卷..."
docker volume rm app_data app_media 2>/dev/null || true

log_info "5. 清理服务器上的旧数据..."
rm -rf "${DATA_DIR}"/*
rm -rf "${MEDIA_DIR}"/*
mkdir -p "${DATA_DIR}/backups"
mkdir -p "${DATA_DIR}/logs"
mkdir -p "${MEDIA_DIR}"

log_info "6. 重新同步本地数据到服务器..."
if [ -f "${PROJECT_DIR}/backend/db.sqlite3" ]; then
    cp "${PROJECT_DIR}/backend/db.sqlite3" "${DATA_DIR}/db.sqlite3"
fi
if [ -d "${PROJECT_DIR}/backend/media" ] && [ "$(ls -A ${PROJECT_DIR}/backend/media)" ]; then
    cp -r "${PROJECT_DIR}/backend/media/"* "${MEDIA_DIR}/"
fi

log_info "7. 构建镜像（串行构建以降低内存占用）..."
docker compose -f docker-compose.standalone.yml build --no-cache backend
docker compose -f docker-compose.standalone.yml build --no-cache frontend
docker compose -f docker-compose.standalone.yml build --no-cache admin

log_info "启动基础服务..."
cp nginx/nginx.standalone.conf nginx/nginx.standalone.https.conf
cp nginx/nginx.standalone.init.conf nginx/nginx.standalone.conf
docker compose -f docker-compose.standalone.yml up -d redis backend frontend admin nginx

log_info "等待服务初始化..."
sleep 15

# =============================================================================
# 7. 数据库迁移与静态文件
# =============================================================================
log_info "执行数据库迁移..."
docker compose -f docker-compose.standalone.yml exec -T backend python manage.py migrate --noinput

log_info "收集静态文件..."
docker compose -f docker-compose.standalone.yml exec -T backend python manage.py collectstatic --noinput

log_info "创建默认管理员账号..."
docker compose -f docker-compose.standalone.yml exec -T backend python manage.py init_admin

# =============================================================================
# 8. 申请 SSL 证书
# =============================================================================
log_info "申请 Let's Encrypt SSL 证书..."
SSL_SUCCESS=false
if docker compose -f docker-compose.standalone.yml run --rm --entrypoint certbot certbot certonly \
    --webroot \
    --webroot-path=/var/www/certbot \
    --email "${EMAIL}" \
    --agree-tos \
    --no-eff-email \
    -d "${DOMAIN}" -d "${DOMAIN_WWW}"; then
    SSL_SUCCESS=true
else
    log_warn "SSL 证书申请失败，请检查域名解析是否正确。将使用 HTTP 模式继续运行。"
fi

if [ "$SSL_SUCCESS" = true ]; then
    log_info "SSL 证书申请成功，切换 HTTPS 配置..."
    cp nginx/nginx.standalone.https.conf nginx/nginx.standalone.conf
else
    log_warn "未检测到 SSL 证书，继续使用 HTTP 配置"
fi

docker compose -f docker-compose.standalone.yml exec nginx nginx -s reload || \
    docker compose -f docker-compose.standalone.yml restart nginx

# =============================================================================
# 9. 启动 Celery 队列
# =============================================================================
log_info "启动 Celery Worker 与 Beat..."
docker compose -f docker-compose.standalone.yml up -d celery-worker celery-beat

# =============================================================================
# 10. 创建每日自动备份任务
# =============================================================================
log_info "配置每日数据备份..."
cat > "${DATA_DIR}/backup.sh" << 'EOF'
#!/bin/bash
set -e
DATA_DIR="/opt/jiajiao-data"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

sqlite3 "${DATA_DIR}/db.sqlite3" ".backup '${DATA_DIR}/backups/db_${TIMESTAMP}.sqlite3'"
tar czf "${DATA_DIR}/backups/media_${TIMESTAMP}.tar.gz" -C /opt jiajiao-media

find "${DATA_DIR}/backups" -name "db_*.sqlite3" -mtime +7 -delete
find "${DATA_DIR}/backups" -name "media_*.tar.gz" -mtime +7 -delete
EOF
chmod +x "${DATA_DIR}/backup.sh"

if ! crontab -l 2>/dev/null | grep -q "jiajiao-backup"; then
    (crontab -l 2>/dev/null; echo "0 3 * * * ${DATA_DIR}/backup.sh # jiajiao-backup") | crontab -
fi

# =============================================================================
# 11. 部署完成
# =============================================================================
log_info "初始化部署完成！"
echo ""
echo "============================================================================="
echo "  访问地址："
echo "    用户端：  https://${DOMAIN}"
echo "    管理后台：https://${DOMAIN}/admin/"
echo ""
echo "  数据位置（已跟代码分离）："
echo "    数据库：  ${DATA_DIR}/db.sqlite3"
echo "    媒体文件：${MEDIA_DIR}/"
echo "    备份目录：${DATA_DIR}/backups"
echo ""
echo "  后续更新请使用："
echo "    sudo bash ${PROJECT_DIR}/scripts/update-ubuntu-standalone.sh"
echo ""
echo "  常用命令："
echo "    cd ${PROJECT_DIR}/docker"
echo "    docker compose -f docker-compose.standalone.yml ps"
echo "    docker compose -f docker-compose.standalone.yml logs -f backend"
echo "============================================================================="
