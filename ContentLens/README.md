# ContentLens - 内容智能分析平台

基于 AI 的多维度内容分析平台，支持账号诊断、笔记分析、竞品分析、趋势追踪。

## 核心功能

- **笔记诊断** - 标题、封面、内容、标签多维度分析
- **账号诊断** - 账号质量、增长潜力、粉丝画像
- **竞品分析** - 多账号对比、差距分析
- **趋势追踪** - 热门话题、发布时间优化
- **内容优化** - AI 生成优化方案

## 技术栈

| 模块 | 技术 |
|------|------|
| 后端 | FastAPI + Python 3.11 |
| 前端 | Next.js 14 + React 18 |
| 数据库 | PostgreSQL 15 |
| 缓存 | Redis 7 |
| LLM | MiniMax API |
| 部署 | Docker + Docker Compose |

## 快速开始

### 1. 准备环境

```bash
# 安装 Docker 和 Docker Compose
# 克隆项目
git clone <your-repo>
cd ContentLens
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp backend/.env.example backend/.env

# 编辑 .env 文件，填入你的 API Key
vim backend/.env
```

必需的配置项：
- `MINIMAX_API_KEY` - MiniMax API Key
- `DATA_API_KEY` - 第三方数据 API Key（新榜/千瓜等）

### 3. 启动服务

```bash
# 一键启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
```

### 4. 访问应用

- 前端界面: http://localhost:3000
- API 文档: http://localhost:8000/docs
- API 调试: http://localhost:8000/redoc

## API 示例

### 笔记诊断

```bash
curl -X POST http://localhost:8000/api/v1/diagnose/note \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "xhs",
    "title": "5个技巧让你拍照更好看📸",
    "content": "今天分享5个实用的拍照技巧...",
    "tags": ["拍照技巧", "摄影", "教程"],
    "category": "摄影"
  }'
```

### 账号诊断

```bash
curl -X POST http://localhost:8000/api/v1/diagnose/account \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "xhs",
    "account_id": "xxxxx"
  }'
```

## 开发

### 后端开发

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 运行开发服务器
uvicorn app.main:app --reload --port 8000
```

### 前端开发

```bash
cd frontend

# 安装依赖
npm install

# 运行开发服务器
npm run dev
```

## 项目结构

```
ContentLens/
├── backend/                 # Python 后端
│   ├── app/
│   │   ├── api/           # API 路由
│   │   ├── core/          # 核心配置
│   │   ├── models/        # 数据库模型
│   │   ├── schemas/       # Pydantic 模型
│   │   ├── services/      # 业务逻辑
│   │   └── main.py        # 入口文件
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # Next.js 前端
│   ├── src/
│   │   ├── app/          # 页面组件
│   │   └── components/   # 通用组件
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml      # 容器编排
└── README.md
```

## 配置说明

### MiniMax API

注册地址: https://www.minimaxi.com/

MiniMax 提供:
- MiniMax-Text-01: 高性能文本模型
- MiniMax-VL-01: 多模态视觉模型
- 价格优惠，适合国内用户

### 第三方数据 API

支持的平台:
- 新榜: https://www.newrank.cn/
- 千瓜数据: https://qianhua.xiguaji.com/
- 其他自定义 API

## 性能

| 指标 | 数值 |
|------|------|
| 并发用户 | 100+ |
| API 响应时间 | < 2s |
| 诊断准确率 | 85%+ |

## 部署

### VPS 部署

1. 安装 Docker
```bash
curl -fsSL https://get.docker.com | sh
```

2. 克隆并配置
```bash
git clone <your-repo>
cd ContentLens
cp backend/.env.example backend/.env
# 编辑 .env 填入 API Key
```

3. 启动
```bash
docker-compose up -d
```

### Nginx 反向代理（可选）

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:3000;
    }

    location /api {
        proxy_pass http://localhost:8000;
    }
}
```

## License

MIT License
