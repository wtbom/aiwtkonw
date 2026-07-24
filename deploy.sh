#!/bin/bash
# 部署脚本 - 在虚拟机上运行
# Usage: bash deploy.sh

set -e

echo "=== AI 智能知识库 - 部署脚本 ==="

# 创建数据目录
mkdir -p data/chroma storage/files

# 复制环境变量（如果不存在）
if [ ! -f backend/.env ]; then
    cp backend/.env.example backend/.env
    echo "已创建 backend/.env，请编辑并填入你的 DeepSeek API Key"
    echo "编辑命令: nano backend/.env"
fi

# 启动服务
echo "正在启动服务..."
sudo docker compose up -d

echo ""
echo "=== 部署完成 ==="
echo "API 地址:   http://localhost:8000"
echo "API 文档:   http://localhost:8000/docs"
echo "Web 后台:   http://localhost:3000"
echo ""
echo "查看日志: sudo docker compose logs -f"
echo "停止服务: sudo docker compose down"
