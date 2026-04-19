#!/bin/bash
# BigRNote 完整一键安装脚本
# 在VPS上直接运行此脚本即可

set -e

echo "=========================================="
echo "  BigRNote VPS 一键安装脚本"
echo "=========================================="

# 1. 更新系统
echo "[1/12] 更新系统..."
apt update && apt upgrade -y

# 2. 安装基础软件
echo "[2/12] 安装基础软件..."
apt install -y python3.11 python3.11-venv python3-pip nginx postgresql postgresql-contrib redis-server curl git

# 3. 启动服务
echo "[3/12] 启动服务..."
systemctl start postgresql
systemctl enable postgresql
systemctl start redis-server
systemctl enable redis-server

# 4. 创建数据库
echo "[4/12] 创建数据库..."
sudo -u postgres psql -c "CREATE USER bigrnote_user WITH ENCRYPTED PASSWORD 'BigRNote2024!';" 2>/dev/null || true
sudo -u postgres psql -c "CREATE DATABASE bigrnote OWNER bigrnote_user;" 2>/dev/null || true
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE bigrnote TO bigrnote_user;" 2>/dev/null || true

# 5. 安装Node.js
echo "[5/12] 安装Node.js..."
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt install -y nodejs

# 6. 创建目录并下载代码
echo "[6/12] 下载代码..."
mkdir -p /root/BigRNote
cd /root/BigRNote

# 这里你需要先打包上传代码，假设已经上传
if [ ! -f "backend/requirements.txt" ]; then
    echo "请先上传BigRNote代码到 /root/BigRNote 目录"
    echo "上传命令：scp -r BigRNote ubuntu@你的IP:/root/"
    exit 1
fi

# 7. 安装后端依赖
echo "[7/12] 安装后端依赖..."
cd /root/BigRNote/backend
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 8. 配置环境变量
echo "[8/12] 配置环境变量..."
if [ ! -f ".env" ]; then
    cat > .env << 'EOF'
MINIMAX_API_KEY=your_minimax_api_key_here
DATA_API_KEY=your_data_api_key_here
DATABASE_URL=postgresql+asyncpg://bigrnote_user:BigRNote2024!@localhost:5432/bigrnote
REDIS_URL=redis://localhost:6379/0
EOF
    echo "请编辑 /root/BigRNote/backend/.env 填入真实API Key"
fi

# 9. 安装前端依赖
echo "[9/12] 安装前端依赖..."
cd /root/BigRNote/frontend
npm install

# 10. 构建前端
echo "[10/12] 构建前端..."
npm run build

# 11. 配置Nginx
echo "[11/12] 配置Nginx..."
cat > /etc/nginx/sites-available/bigrnote << 'EOF'
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_read_timeout 300s;
    }
}
EOF

ln -sf /etc/nginx/sites-available/bigrnote /etc/nginx/sites-enabled/bigrnote
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl restart nginx

# 12. 配置防火墙
echo "[12/12] 配置防火墙..."
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 8000/tcp
ufw allow 3000/tcp
ufw --force enable

echo ""
echo "=========================================="
echo "  安装完成！"
echo "=========================================="
echo ""
echo "下一步："
echo "1. 编辑 /root/BigRNote/backend/.env 填入API Key"
echo "2. 启动后端: cd /root/BigRNote/backend && source venv/bin/activate && nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 &"
echo "3. 启动前端: cd /root/BigRNote/frontend && npm start &"
echo ""
echo "访问地址："
echo "  网站: http://你的VPS_IP"
echo "  API: http://你的VPS_IP:8000/docs"
echo "=========================================="
