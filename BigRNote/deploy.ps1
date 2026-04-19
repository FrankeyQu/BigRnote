# ============================================
# 巨薯 BigRNote 部署脚本 (Windows)
# ============================================

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  巨薯 BigRNote 部署脚本" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

# 检查Docker
Write-Host "检查Docker环境..." -ForegroundColor Yellow
$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) {
    Write-Host "Docker 未安装，请先安装 Docker Desktop" -ForegroundColor Red
    exit 1
}

# 检查.env文件
if (-not (Test-Path ".env")) {
    Write-Host "创建 .env 配置文件..." -ForegroundColor Yellow
    @"
# MiniMax API (必须填入)
MINIMAX_API_KEY=your_minimax_api_key_here

# Just One API (必须填入)
DATA_API_KEY=your_data_api_key_here
"@ | Out-File -FilePath ".env" -Encoding utf8
    Write-Host "请编辑 .env 文件填入你的API Key" -ForegroundColor Red
}

# 创建必要目录
Write-Host "创建必要目录..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "nginx/ssl" | Out-Null
New-Item -ItemType Directory -Force -Path "backend/models" | Out-Null
New-Item -ItemType Directory -Force -Path "frontend/.next" | Out-Null

# 停止旧服务
Write-Host "停止旧服务..." -ForegroundColor Yellow
docker-compose down 2>$null

# 构建并启动
Write-Host "构建镜像..." -ForegroundColor Yellow
docker-compose build --no-cache

Write-Host "启动服务..." -ForegroundColor Yellow
docker-compose up -d

# 等待启动
Start-Sleep -Seconds 10

# 显示状态
Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  部署完成！" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "📍 访问地址：" -ForegroundColor Cyan
Write-Host "   前端界面: http://localhost:3000" -ForegroundColor White
Write-Host "   API文档:  http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "📝 常用命令：" -ForegroundColor Cyan
Write-Host "   查看日志: docker-compose logs -f" -ForegroundColor White
Write-Host "   停止服务: docker-compose down" -ForegroundColor White
Write-Host "   重启服务: docker-compose restart" -ForegroundColor White
Write-Host ""

# 显示服务状态
docker-compose ps
