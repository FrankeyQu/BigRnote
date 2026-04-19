#!/bin/bash

# ============================================
# 巨薯 BigRNote API 测试脚本
# ============================================

API_URL="http://localhost:8000/api/v1"

echo "============================================"
echo "  巨薯 BigRNote API 测试"
echo "============================================"

# 1. 健康检查
echo ""
echo "1️⃣ 健康检查..."
curl -s http://localhost:8000/health | jq '.'

# 2. 测试笔记诊断
echo ""
echo "2️⃣ 测试笔记诊断..."
curl -s -X POST "${API_URL}/diagnose/note" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "xiaohongshu",
    "title": "5个技巧让你拍照更好看📸",
    "content": "今天分享5个实用的拍照技巧，让你轻松拍出好看的照片！",
    "tags": ["拍照技巧", "摄影", "教程"],
    "category": "photography"
  }' | jq '.'

# 3. 测试调度器统计
echo ""
echo "3️⃣ 调度器统计..."
curl -s "${API_URL}/scheduler/stats" | jq '.'

# 4. 测试模型统计
echo ""
echo "4️⃣ 模型训练统计..."
curl -s "${API_URL}/learner/stats" | jq '.'

echo ""
echo "============================================"
echo "  测试完成"
echo "============================================"
