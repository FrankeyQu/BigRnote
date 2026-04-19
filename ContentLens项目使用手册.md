# ContentLens 内容分析平台 - 使用手册

> 版本：2.0.0
> 最后更新：2024年4月18日

---

## 📖 目录

1. [项目概述](#项目概述)
2. [快速开始](#快速开始)
3. [服务管理](#服务管理)
4. [功能使用](#功能使用)
5. [数据采集](#数据采集)
6. [API配置](#api配置)
7. [故障排查](#故障排查)

---

## 📋 项目概述

### 项目架构

```
┌─────────────────────────────────────────────────────┐
│                    用户浏览器                         │
│                  http://82.156.43.48                │
└────────────────────┬────────────────────────────────┘
                     │
              ┌──────▼──────┐
              │   Nginx     │  端口 80
              │  反向代理    │
              └──────┬──────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
   ┌────▼────┐  ┌───▼────┐  ┌──▼─────┐
   │  Next   │  │ FastAPI │  │ MiniMax│
   │  前端   │  │  后端   │  │   AI   │
   │ :3000   │  │ :8000   │  │  API   │
   └─────────┘  └────┬────┘  └────────┘
                      │
              ┌──────▼──────┐
              │  PostgreSQL │  数据库
              │    Redis    │  缓存
              └─────────────┘
```

### 技术栈

- **前端**: Next.js 14 + React + TypeScript
- **后端**: FastAPI + Python 3.12
- **数据库**: PostgreSQL 16
- **缓存**: Redis 7
- **AI引擎**: MiniMax M2.7-highspeed
- **数据源**: Just One API（小红书、抖音等平台数据）

### 功能模块

| 功能 | 说明 | 状态 |
|------|------|------|
| 笔记诊断 | 分析单篇笔记的质量和优化建议 | ✅ 可用 |
| 账号诊断 | 分析账号整体情况和内容策略 | ⚠️ 需配置数据 |
| 趋势分析 | 分析热门话题和趋势 | ⚠️ 需配置数据 |
| 竞品分析 | 对比分析竞争对手 | ⚠️ 需配置数据 |
| AI优化 | 自动生成内容优化建议 | ✅ 可用 |

---

## 🚀 快速开始

### 访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| **前端应用** | http://82.156.43.48 | 用户界面 |
| **API文档** | http://82.156.43.48:8000/docs | Swagger API文档 |
| **健康检查** | http://82.156.43.48:8000/health | 服务状态 |

### 首次使用检查清单

1. ✅ 服务是否运行
2. ✅ API密钥是否配置
3. ✅ 数据库连接是否正常
4. ✅ Just One API是否可用

**快速检查命令**：
```bash
ssh ubuntu@82.156.43.48 "curl -s http://localhost:8000/health"
```

---

## ⚙️ 服务管理

### 查看服务状态

```bash
# SSH登录到VPS
ssh ubuntu@82.156.43.48

# 查看所有相关服务
ps aux | grep -E '(uvicorn|next-server|nginx|postgres|redis)' | grep -v grep

# 查看具体端口占用
sudo netstat -tlnp | grep -E '(3000|8000|80|5432|6379)'
```

### 启动/停止服务

```bash
# 后端服务
cd /home/ubuntu/backend
source venv/bin/activate

# 启动后端
uvicorn app.main:app --host 0.0.0.0 --port 8000 > /var/log/bigrnote/app.log 2>&1 &

# 停止后端
pkill -f uvicorn

# 前端服务
cd /home/ubuntu/frontend/.next/standalone
PORT=3000 node server.js > /var/log/bigrnote/frontend.log 2>&1 &

# 停止前端
pkill -f 'next-server'

# Nginx
sudo systemctl restart nginx
sudo systemctl status nginx

# PostgreSQL
sudo systemctl restart postgresql
sudo systemctl status postgresql

# Redis
sudo systemctl restart redis-server
sudo systemctl status redis-server
```

### 查看日志

```bash
# 后端日志
tail -f /var/log/bigrnote/app.log

# 前端日志
tail -f /var/log/bigrnote/frontend.log

# Nginx访问日志
sudo tail -f /var/log/nginx/access.log

# Nginx错误日志
sudo tail -f /var/log/nginx/error.log

# PostgreSQL日志
sudo tail -f /var/log/postgresql/postgresql-16-main.log
```

---

## 📝 功能使用

### 1. 笔记诊断（已可用 ✅）

**功能说明**：分析单篇笔记的标题、内容、标签等，给出评分和优化建议。

**使用方法**：
1. 打开 http://82.156.43.48
2. 在"笔记诊断"页面输入：
   - 笔记标题
   - 笔记正文
   - 标签（可选）
   - 平台类型（小红书/抖音等）
3. 点击"开始诊断"
4. 查看分析结果

**API调用示例**：
```bash
curl -X POST http://82.156.43.48:8000/api/v1/diagnose/note \
  -H "Content-Type: application/json" \
  -d '{
    "title": "你的笔记标题",
    "content": "你的笔记正文内容...",
    "platform": "xhs",
    "tags": ["标签1", "标签2"]
  }'
```

**返回结果**：
- 标题评分（0-100分）
- 内容评分（0-100分）
- 标签评分（0-100分）
- 综合评分（0-100分）
- 具体问题列表
- 优化建议
- 优化后的标题和正文

---

### 2. 账号诊断（需数据 ⚠️）

**功能说明**：分析某个账号的整体情况，包括内容质量、发布规律、粉丝互动等。

**前置条件**：
1. ✅ 已配置 Just One API 密钥
2. ✅ 已采集该账号的笔记数据

**使用方法**：
1. 在后台添加要分析的账号
2. 使用数据采集功能获取该账号的笔记数据
3. 在"账号诊断"页面选择账号
4. 点击"开始诊断"

**注意**：目前数据库中还没有真实数据，需要先使用"数据采集"功能。

---

### 3. 趋势分析（需数据 ⚠️）

**功能说明**：分析当前热门话题和趋势，帮助创作者抓住热点。

**前置条件**：
- ✅ 已配置 Just One API 密钥
- ✅ 系统已采集足够的趋势数据

**使用方法**：
1. 进入"趋势分析"页面
2. 选择要分析的平台（小红书/抖音）
3. 选择时间范围
4. 点击"分析趋势"

---

### 4. 竞品分析（需数据 ⚠️）

**功能说明**：对比分析多个账号，找出差距和机会。

**前置条件**：
- ✅ 已配置 Just One API 密钥
- ✅ 已添加多个竞品账号

**使用方法**：
1. 在"竞品管理"中添加竞品账号
2. 采集竞品账号的数据
3. 进入"竞品分析"页面
4. 选择要对比的账号
5. 点击"开始分析"

---

## 🔍 数据采集

> 这是让其他功能（账号诊断、趋势分析等）可用的关键步骤！

### 采集流程

```
1. 配置 Just One API 密钥
       ↓
2. 调用 Just One API 采集数据
       ↓
3. 数据存入 PostgreSQL 数据库
       ↓
4. 账号诊断、趋势分析等功能可用
```

### 第一步：配置 Just One API

```bash
# 编辑配置文件
ssh ubuntu@82.156.43.48
sudo nano /home/ubuntu/backend/.env
```

确保以下配置正确：
```env
DATA_API_KEY=0xCVYqcPzMq62z0C          # 你的Just One API密钥
DATA_API_URL=https://api.justoneapi.com  # API地址
DATA_API_PROVIDER=just_one               # 提供商
```

### 第二步：采集数据（待开发）

> ⚠️ 数据采集接口目前还未实现，需要编写代码调用 Just One API。

**Just One API 文档**：https://docs.justoneapi.com/

**采集示例**（需要实现的代码）：
```python
# 伪代码 - 待实现
import requests

def collect_user_notes(user_id: str):
    """采集指定用户的笔记数据"""
    response = requests.post(
        'https://api.justoneapi.com/v1/xhs/notes',
        headers={'Authorization': f'Bearer {API_KEY}'},
        json={'user_id': user_id}
    )
    return response.json()

def collect_trending_topics(platform: str):
    """采集热门话题"""
    response = requests.get(
        'https://api.justoneapi.com/v1/trending',
        headers={'Authorization': f'Bearer {API_KEY}'},
        params={'platform': platform}
    )
    return response.json()
```

### 第三步：数据存储

采集的数据会自动存入 PostgreSQL 数据库的以下表：
- `notes` - 笔记数据
- `category_stats` - 分类统计
- `diagnosis_history` - 诊断历史

---

## 🔑 API配置

### MiniMax API（AI分析引擎）

**用途**：用于AI内容分析和优化建议

**配置步骤**：
1. 注册 MiniMax 账号：https://platform.minimaxi.com/
2. 获取 API 密钥
3. 更新配置文件：
```bash
ssh ubuntu@82.156.43.48
sudo nano /home/ubuntu/backend/.env

# 修改以下行
MINIMAX_API_KEY=你的真实密钥
MINIMAX_API_URL=https://api.minimaxi.com/anthropic
MINIMAX_MODEL=MiniMax-M2.7-highspeed
```

4. 重启后端服务：
```bash
pkill -f uvicorn
cd /home/ubuntu/backend && source venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 &
```

### Just One API（数据采集）

**用途**：采集小红书、抖音等平台的数据

**配置步骤**：
1. 注册 Just One API：https://docs.justoneapi.com/
2. 获取 API 密钥
3. 更新配置文件：
```bash
ssh ubuntu@82.156.43.48
sudo nano /home/ubuntu/backend/.env

# 修改以下行
DATA_API_KEY=你的真实密钥
DATA_API_URL=https://api.justoneapi.com
```

4. 重启后端服务

### 查看当前配置

```bash
ssh ubuntu@82.156.43.48
cat /home/ubuntu/backend/.env
```

---

## 🐛 故障排查

### 服务无法启动

**问题**：执行启动命令后，服务没有响应

**排查步骤**：
```bash
# 1. 检查端口占用
sudo netstat -tlnp | grep -E '(3000|8000)'

# 2. 查看错误日志
cat /var/log/bigrnote/app.log

# 3. 手动启动看报错
cd /home/ubuntu/backend
source venv/bin/activate
python -c "from app.main import app; print('导入成功')"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### API返回401错误

**问题**：调用API时返回401未授权错误

**原因**：API密钥未配置或已过期

**解决**：
```bash
# 检查配置
grep API_KEY /home/ubuntu/backend/.env

# 更新为真实密钥
sudo nano /home/ubuntu/backend/.env

# 重启服务
pkill -f uvicorn
cd /home/ubuntu/backend && source venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 &
```

### 数据库连接失败

**问题**：后端无法连接数据库

**排查步骤**：
```bash
# 1. 检查PostgreSQL状态
sudo systemctl status postgresql

# 2. 测试数据库连接
PGPASSWORD=BigRNote2024! psql -h localhost -U bigrnote -d bigrnote -c 'SELECT 1;'

# 3. 检查数据库配置
cat /home/ubuntu/backend/.env | grep DATABASE
```

### 前端显示404或空白

**问题**：访问 http://82.156.43.48 显示404或空白

**排查步骤**：
```bash
# 1. 检查前端服务状态
ps aux | grep node | grep -v grep

# 2. 检查Nginx配置
sudo nginx -t

# 3. 查看Nginx日志
sudo tail -20 /var/log/nginx/error.log

# 4. 测试前端直接访问
curl http://localhost:3000
```

### MiniMax API调用失败

**问题**：笔记诊断功能返回错误

**排查步骤**：
```bash
# 1. 检查API密钥
grep MINIMAX /home/ubuntu/backend/.env

# 2. 测试API连通性
curl -X POST https://api.minimaxi.com/anthropic \
  -H "Authorization: Bearer 你的密钥" \
  -H "Content-Type: application/json" \
  -d '{"model":"MiniMax-M2.7-highspeed","messages":[{"role":"user","content":"hi"}]}'

# 3. 查看后端日志
tail -50 /var/log/bigrnote/app.log
```

---

## 📊 常用命令速查

```bash
# 连接VPS
ssh ubuntu@82.156.43.48

# 查看服务状态
ps aux | grep -E '(uvicorn|next-server)' | grep -v grep

# 重启后端
pkill -f uvicorn && cd /home/ubuntu/backend && source venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 > /var/log/bigrnote/app.log 2>&1 &

# 重启前端
pkill -f 'next-server' && cd /home/ubuntu/frontend/.next/standalone && PORT=3000 node server.js > /var/log/bigrnote/frontend.log 2>&1 &

# 重启Nginx
sudo systemctl restart nginx

# 查看后端日志
tail -f /var/log/bigrnote/app.log

# 健康检查
curl -s http://localhost:8000/health

# API测试
curl -X POST http://localhost:8000/api/v1/diagnose/note \
  -H "Content-Type: application/json" \
  -d '{"title":"测试","content":"测试内容","platform":"xhs"}'

# 数据库连接测试
PGPASSWORD=BigRNote2024! psql -h localhost -U bigrnote -d bigrnote -c 'SELECT version();'
```

---

## 📞 获取帮助

- **项目文档**: 查看项目 README.md
- **API文档**: http://82.156.43.48:8000/docs
- **配置文件**: /home/ubuntu/backend/.env
- **备份文件**: /home/ubuntu/backups/

---

> 📝 如有问题，请检查日志文件或联系技术支持。
