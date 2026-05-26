@echo off
chcp 65001 >nul
cd /d E:\code\groupchat\backend

echo ========================================
echo   测试 SQLite 持久化存储
echo ========================================
echo.

echo [1] 检查数据库初始化...
python -c "from app.database.store import store; print('OK: 数据库初始化成功'); print('数据库路径:', store.db_path)"

echo.
echo [2] 测试创建群组...
python -c "
from app.database.store import store
group = store.create_group(name='测试群', description='持久化测试')
print('OK: 创建群组成功, ID:', group.id)
"

echo.
echo [3] 检查群组是否保存...
python -c "
from app.database.store import store
groups = store.get_all_groups()
print('OK: 数据库中现有群组数:', len(groups))
for g in groups:
    print('  -', g.name)
"

echo.
echo [4] 启动后端服务...
echo ========================================
echo 后端服务地址: http://localhost:19000
echo API文档: http://localhost:19000/docs
echo ========================================
echo.
echo 按 Ctrl+C 停止服务
echo.
python -m uvicorn app.main:app --host 0.0.0.0 --port 19000 --reload
