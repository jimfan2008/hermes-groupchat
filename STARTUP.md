# Hermes 群聊系统 - 启动指南

## 项目结构

```
hermes-group-chat/
├── backend/          # FastAPI 后端 (端口 19000)
├── frontend/         # Vue 3 前端 (端口 5173)
└── STARTUP.md        # 本文件
```

## 前置要求

1. **Python 3.10+** - 用于后端
2. **Node.js 18+** - 用于前端
3. **WSL Ubuntu-24.04** - 需要访问 Hermes Agent profiles

## 启动后端

### Windows (PowerShell/CMD)

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 19000
```

### Linux/WSL

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 19000
```

后端将运行在: http://localhost:19000
API 文档: http://localhost:19000/docs

## 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端将运行在: http://localhost:5173

## 配置

### 后端配置 (.env)

在 `backend/` 目录创建 `.env` 文件:

```env
BACKEND_HOST=0.0.0.0
BACKEND_PORT=19000
WSL_DISTRO_NAME=Ubuntu-24.04
HERMES_PROFILES_PATH=/home/jim/.hermes/profiles
AGENT_TIMEOUT=60
MAX_CONCURRENT_AGENTS=5
```

### WSL 文件系统访问

确保可以从 Windows 访问 WSL 文件系统:
- 路径: `\\wsl.localhost\Ubuntu-24.04\home\jim\.hermes\profiles`
- 或在 WSL 中直接运行后端

## 功能使用

1. **创建群组**: 点击侧边栏 "+" 按钮
2. **添加成员**: 创建时选择或后续添加 Hermes Agent profiles
3. **发送消息**: 在聊天输入框输入并发送
4. **开始会议**: 点击"开始会议"按钮,选择主持 agent 和议题
5. **结束会议**: 点击"结束会议"按钮

## 故障排查

### Profiles 无法加载

- 确认 WSL Ubuntu-24.04 已安装
- 确认 `/home/jim/.hermes/profiles` 目录存在
- 检查配置文件权限

### Gateway 连接失败

- 确认各 agent 的 Gateway 已启动
- 检查 `config.yaml` 中的端口配置
- 查看后端日志获取详细错误信息

### WebSocket 连接失败

- 确认后端正在运行
- 检查防火墙设置
- 查看浏览器控制台错误信息
