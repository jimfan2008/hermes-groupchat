@echo off
chcp 65001 >nul
echo ========================================
echo   Hermes 群聊系统启动脚本
echo ========================================
echo.

REM 检查是否在正确的目录
if not exist "backend" (
    echo 错误: 请在项目根目录运行此脚本
    pause
    exit /b 1
)

if not exist "frontend" (
    echo 错误: 请在项目根目录运行此脚本
    pause
    exit /b 1
)

echo [1/3] 检查后端环境...
cd backend
if not exist ".env" (
    echo 创建默认 .env 配置文件...
    echo BACKEND_HOST=0.0.0.0 > .env
    echo BACKEND_PORT=19000 >> .env
    echo WSL_DISTRO_NAME=Ubuntu-24.04 >> .env
    echo HERMES_PROFILES_PATH=/home/jim/.hermes/profiles >> .env
    echo AGENT_TIMEOUT=60 >> .env
    echo MAX_CONCURRENT_AGENTS=5 >> .env
)

echo.
echo [2/3] 启动后端服务 (端口 19000)...
start "Hermes Backend" cmd /k "python -m uvicorn app.main:app --host 0.0.0.0 --port 19000"
timeout /t 3 /nobreak >nul

cd ..\frontend

echo.
echo [3/3] 启动前端服务 (端口 5173)...
echo 检查前端依赖...
if not exist "node_modules" (
    echo 安装依赖...
    call npm install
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
echo   rm -rf node_modules package-lock.json
echo   npm install
echo.
pause
