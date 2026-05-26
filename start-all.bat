@echo off
chcp 65001 >nul
echo ========================================
echo   Hermes 群聊系统启动脚本
echo ========================================
echo.

REM 检查是否在正确的目录
if not exist "backend" (
    echo 错误: backend 目录不存在
    pause
    exit /b 1
)

if not exist "frontend" (
    echo 错误: frontend 目录不存在
    pause
    exit /b 1
)

echo [步骤 1/2] 启动后端服务 (WSL)...
echo.
start "Hermes Backend (WSL)" cmd /k "wsl -d Ubuntu-24.04 bash -c \"cd /home/jim/hermes-group-chat-backend && python3 -m uvicorn app.main:app --host 0.0.0.0 --port 19000\""
echo 等待后端启动...
timeout /t 4 /nobreak >nul

echo.
echo [步骤 2/2] 启动前端服务...
echo.
cd frontend

REM 检查依赖
if not exist "node_modules" (
    echo 安装前端依赖...
    call npm install
    if errorlevel 1 (
        echo.
        echo 错误: npm install 失败
        echo 请尝试手动执行: cd frontend ^&^& npm install
        pause
        exit /b 1
    )
)

start "Hermes Frontend" cmd /k "npm run dev"

echo.
echo ========================================
echo   服务启动中...
echo ========================================
echo.
echo 后端: http://localhost:19000
echo API文档: http://localhost:19000/docs
echo 前端: http://localhost:5173
echo.
echo 等待服务完全启动...
timeout /t 5 /nobreak >nul

echo.
echo 正在打开浏览器...
start http://localhost:5173

echo.
echo ========================================
echo   启动完成!
echo ========================================
echo.
echo 提示:
echo - 两个命令行窗口已打开(后端和前端)
echo - 按 Ctrl+C 可停止服务
echo - 浏览器已自动打开前端页面
echo.
echo 如遇依赖问题，请执行:
echo   cd frontend
echo   rmdir /s /q node_modules
echo   del package-lock.json
echo   npm install
echo.
pause
