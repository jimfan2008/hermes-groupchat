#!/bin/bash

echo "========================================"
echo "  Hermes 群聊系统启动脚本"
echo "========================================"
echo ""

# 检查是否在正确的目录
if [ ! -d "backend" ]; then
    echo "错误: 请在项目根目录运行此脚本"
    exit 1
fi

if [ ! -d "frontend" ]; then
    echo "错误: 请在项目根目录运行此脚本"
    exit 1
fi

echo "[1/3] 检查后端环境..."
cd backend

if [ ! -f ".env" ]; then
    echo "创建默认 .env 配置文件..."
    cat > .env << EOF
BACKEND_HOST=0.0.0.0
BACKEND_PORT=19000
WSL_DISTRO_NAME=Ubuntu-24.04
HERMES_PROFILES_PATH=/home/jim/.hermes/profiles
AGENT_TIMEOUT=60
MAX_CONCURRENT_AGENTS=5
EOF
fi

echo "[2/3] 启动后端服务 (端口 19000)..."
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 19000 --reload &
BACKEND_PID=$!
sleep 3

cd ../frontend

echo "[3/3] 启动前端服务 (端口 5173)..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo "========================================"
echo "  服务启动中..."
echo "========================================"
echo ""
echo "后端: http://localhost:19000"
echo "API文档: http://localhost:19000/docs"
echo "前端: http://localhost:5173"
echo ""
echo "等待服务完全启动..."
sleep 5

echo ""
echo "正在打开浏览器..."
if command -v xdg-open &> /dev/null; then
    xdg-open http://localhost:5173
elif command -v open &> /dev/null; then
    open http://localhost:5173
fi

echo ""
echo "========================================"
echo "  启动完成!"
echo "========================================"
echo ""
echo "提示:"
echo "- 后端 PID: $BACKEND_PID"
echo "- 前端 PID: $FRONTEND_PID"
echo "- 按 Ctrl+C 可停止所有服务"
echo "- 浏览器已自动打开前端页面"
echo ""

# 等待用户中断
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
