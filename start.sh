#!/bin/bash

# Firelens AI Server 启动脚本

echo "🔥 启动 Firelens AI Server..."

# 检查 Python 版本
python_version=$(python3 --version 2>&1)
echo "Python 版本: $python_version"

# 检查虚拟环境
if [[ "$VIRTUAL_ENV" != "" ]]; then
    echo "✅ 虚拟环境已激活: $VIRTUAL_ENV"
else
    echo "⚠️  建议在虚拟环境中运行"
fi

# 检查依赖
echo "📦 检查依赖..."
pip install -r requirements.txt

# 检查环境配置
if [ ! -f ".env" ]; then
    echo "⚠️  未找到 .env 文件，使用默认配置"
    echo "💡 请复制 env.example 为 .env 并配置相应的环境变量"
fi

# 启动应用
echo "🚀 启动应用..."
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

