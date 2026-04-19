#!/bin/bash

# ============================================
# 巨薯 BigRNote 一键部署脚本
# ============================================

set -e

echo "============================================"
echo "  巨薯 BigRNote 部署脚本"
echo "============================================"

# 检查Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装，正在安装..."
    curl -fsSL https://get.docker.com | sh
    systemctl start docker
    systemctl enable docker
fi

# 检查Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose 未安装，正在安装..."
    curl -L "https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-$(uname)-$(uname -m)" -o /usr/local/bin/docker-compose
    chmod +x /usr/local/bin/docker-compose
fi

echo "✅ Docker 环境检查完成"

# 检查.env文件
if [ ! -f .env ]; then
    echo "⚠️  .env 文件不存在，创建默认配置..."
    cat > .env << 'EOF'
# MiniMax API (必须填入)
MINIMAX_API_KEY=your_minimax_api_key_here

# Just One API (必须填入)
DATA_API_KEY=your_data_api_key_here
EOF
    echo "请编辑 .env 文件填入你的API Key"
fi

# 创建必要目录
echo "📁 创建必要目录..."
mkdir -p nginx/ssl
mkdir -p backend/models
mkdir -p frontend/.next

# 拉取最新代码（如果有git）
if [ -d .git ]; then
    echo "📥 拉取最新代码..."
    git pull origin main || git pull origin master
fi

# 构建并启动服务
echo "🚀 启动服务..."
docker-compose down 2>/dev/null || true
docker-compose build --no-cache
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo "📊 检查服务状态..."
docker-compose ps

# 检查健康状态
echo "❤️ 健康检查..."
sleep 5

echo ""
echo "============================================"
echo "  部署完成！"
echo "============================================"
echo ""
echo "📍 访问地址："
echo "   前端界面: http://你的服务器IP:3000"
echo "   API文档:  http://你的服务器IP:8000/docs"
echo "   Nginx:    http://你的服务器IP"
echo ""
echo "📝 后续操作："
echo "   1. 编辑 .env 填入API Key"
echo "   2. 重启服务: docker-compose restart"
echo "   3. 查看日志: docker-compose logs -f"
echo ""
echo "============================================"
