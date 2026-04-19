#!/bin/bash

# ============================================
# 巨薯 BigRNote 快速启动脚本
# ============================================

# 颜色
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  巨薯 BigRNote 快速启动${NC}"
echo -e "${GREEN}============================================${NC}"

# 检查.env
if [ ! -f .env ]; then
    echo -e "${RED}❌ .env 文件不存在${NC}"
    echo "请先运行 deploy.sh 或手动创建 .env 文件"
    exit 1
fi

# 启动服务
echo -e "${YELLOW}🚀 启动服务...${NC}"
docker-compose up -d

# 等待启动
sleep 5

# 显示状态
echo ""
echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}  服务状态${NC}"
echo -e "${GREEN}============================================${NC}"
docker-compose ps

echo ""
echo -e "${GREEN}✅ 服务已启动！${NC}"
echo ""
echo "📍 访问地址："
echo "   前端界面: http://localhost:3000"
echo "   API文档:  http://localhost:8000/docs"
echo ""
echo "📝 常用命令："
echo "   查看日志: docker-compose logs -f"
echo "   停止服务: docker-compose down"
echo "   重启服务: docker-compose restart"
echo ""
