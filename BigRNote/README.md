# 巨薯 BigRNote 传统部署指南

> 不需要本地Docker，直接上传代码到VPS部署

---

## 一、VPS 环境要求

- 系统：Ubuntu 20.04+ / CentOS 7+
- 内存：2GB+
- 磁盘：20GB+

---

## 二、VPS 上执行以下命令

### 1. 安装基础环境

```bash
# Ubuntu
apt update && apt upgrade -y
apt install -y python3.11 python3.11-venv python3-pip nginx postgresql postgresql-contrib redis-server curl git

# 启动服务
systemctl start postgresql
systemctl enable postgresql
systemctl start redis-server
systemctl enable redis-server
```

### 2. 创建数据库

```bash
sudo -u postgres psql << EOF
CREATE DATABASE bigrnote;
CREATE USER bigrnote_user WITH ENCRYPTED PASSWORD 'BigRNote2024!';
GRANT ALL PRIVILEGES ON DATABASE bigrnote TO bigrnote_user;
\q
EOF
```

### 3. 上传代码

```bash
# 在本地打包
cd BigRNote
tar -czvf bigrnote.tar.gz .

# 上传到VPS
scp bigrnote.tar.gz root@你的VPS_IP:/root/

# VPS上解压
ssh root@你的VPS_IP
cd /root
tar -xzvf bigrnote.tar.gz
cd BigRNote
```

### 4. 安装Python依赖

```bash
cd backend

# 创建虚拟环境
python3.11 -m venv venv
source venv/bin/activate

# 安装依赖
pip install --upgrade pip
pip install -r requirements.txt

# 回到上级目录
cd ..
```

### 5. 配置环境变量

```bash
cp backend/.env.example backend/.env
nano backend/.env
```

填入你的API Key：
```env
MINIMAX_API_KEY=你的MiniMax密钥
DATA_API_KEY=你的JustOne密钥
DATABASE_URL=postgresql+asyncpg://bigrnote_user:BigRNote2024!@localhost:5432/bigrnote
REDIS_URL=redis://localhost:6379/0
```

### 6. 初始化数据库

```bash
cd backend
source ../venv/bin/activate
python -c "from app.core.database import init_db; import asyncio; asyncio.run(init_db())"
```

### 7. 运行后端

```bash
# 测试运行
source venv/bin/activate
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &

# 检查是否运行
curl http://localhost:8000/health
```

### 8. 安装前端

```bash
cd frontend

# 安装Node.js
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt install -y nodejs

# 安装依赖
npm install

# 构建
npm run build

# 运行
npm start &
```

### 9. 配置Nginx

```bash
cp nginx/nginx.conf /etc/nginx/sites-available/bigrnote
ln -s /etc/nginx/sites-available/bigrnote /etc/nginx/sites-enabled/
rm /etc/nginx/sites-enabled/default
nginx -t
systemctl restart nginx
```

### 10. 配置防火墙

```bash
ufw allow 80
ufw allow 443
ufw allow 8000
ufw allow 3000
ufw enable
```

---

## 三、访问服务

- **Nginx**: http://你的VPS_IP
- **前端**: http://你的VPS_IP:3000
- **后端API**: http://你的VPS_IP:8000
- **API文档**: http://你的VPS_IP:8000/docs

---

## 四、常用命令

```bash
# 重启后端
pkill -f uvicorn
cd /root/BigRNote/backend
source venv/bin/activate
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &

# 重启前端
pkill -f "npm start"
cd /root/BigRNote/frontend
npm start &

# 查看日志
tail -f /root/BigRNote/backend/backend.log

# 更新代码
cd /root/BigRNote
git pull  # 如果用git
# 或者重新上传代码包
```

---

## 五、开机自启（可选）

```bash
cat > /etc/systemd/system/bigrnote-backend.service << EOF
[Unit]
Description=BigRNote Backend
After=network.target postgresql.service redis-server.service

[Service]
User=root
WorkingDirectory=/root/BigRNote/backend
ExecStart=/root/BigRNote/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl enable bigrnote-backend
systemctl start bigrnote-backend
```
