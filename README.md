# Hermes 群聊系统

一个仿 Discord 风格的 Web 应用,支持创建群组、将 Hermes Agent profiles 加入群聊、实现多 Agent 实时互动讨论功能。

## 功能特性

- 自动发现和加载所有 Hermes Agent profiles
- 创建和管理多个群聊
- 将任意 agents 加入群聊
- 实时群内消息互动 (SSE 流式显示)
- 会议主持模式 (指定主持、轮流发言)
- 自主讨论模式 (多 agent 自由讨论)
- 类 Discord 的现代化 UI 界面
- 完整的群组管理功能

## 技术栈

**后端**:
- FastAPI (Python) - 端口 19000
- WebSocket - 实时通信
- HTTPX - 异步 HTTP 客户端
- PyYAML - 配置文件解析

**前端**:
- Vue 3 + TypeScript
- Vite - 构建工具
- Pinia - 状态管理
- Tailwind CSS - 样式框架
- WebSocket - 与后端通信

## 项目结构

```
hermes-group-chat/
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── main.py            # 应用入口
│   │   ├── config.py          # 配置管理
│   │   ├── models.py          # 数据模型
│   │   ├── routes/
│   │   │   ├── profiles.py    # Profile API
│   │   │   ├── groups.py      # 群组 API
│   │   │   └── websocket.py   # WebSocket 处理
│   │   ├── services/
│   │   │   ├── profile_scanner.py    # Profile 扫描
│   │   │   ├── gateway_client.py     # Gateway 客户端
│   │   │   └── coordinator.py        # 对话协调器
│   │   ├── utils/
│   │   │   └── wsl_fs.py      # WSL 文件系统工具
│   │   └── database/
│   │       └── store.py       # 数据存储
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── components/
│   │   │   ├── Sidebar.vue           # 侧边栏
│   │   │   ├── ChatArea.vue          # 聊天区域
│   │   │   ├── MemberList.vue        # 成员列表
│   │   │   ├── MessageItem.vue       # 消息项
│   │   │   ├── CreateGroupModal.vue  # 创建群组对话框
│   │   │   └── MeetingControls.vue   # 会议控制
│   │   ├── stores/
│   │   │   ├── profiles.ts           # Profiles 状态
│   │   │   ├── groups.ts             # 群组状态
│   │   │   └── chat.ts               # 聊天状态
│   │   ├── composables/
│   │   │   └── useWebSocket.ts       # WebSocket hook
│   │   ├── types/
│   │   │   └── index.ts              # 类型定义
│   │   ├── App.vue
│   │   └── main.ts
│   ├── package.json
│   └── vite.config.ts
│
├── STARTUP.md                 # 启动指南
└── README.md                  # 本文件
```

## 快速开始

### 前置要求

1. Python 3.10+
2. Node.js 18+
3. WSL Ubuntu-24.04 (用于访问 Hermes Agent profiles)

### 安装和运行

#### 后端

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 19000
```

后端运行在: http://localhost:19000
API 文档: http://localhost:19000/docs

#### 前端

```bash
cd frontend
npm install
npm run dev
```

前端运行在: http://localhost:5173

## 配置

### 后端配置

在 `backend/` 目录创建 `.env` 文件:

```env
BACKEND_HOST=0.0.0.0
BACKEND_PORT=19000
WSL_DISTRO_NAME=Ubuntu-24.04
HERMES_PROFILES_PATH=/home/jim/.hermes/profiles
AGENT_TIMEOUT=60
MAX_CONCURRENT_AGENTS=5
```

### Agent Gateway 端口

每个 agent profile 的 Gateway 端口从各自的 `config.yaml` 文件中读取:
- 位置: `/home/jim/.hermes/profiles/{name}/config.yaml`
- 字段: `platforms.api_server.extra.port`

## API 端点

### Profiles
- `GET /api/profiles/` - 获取所有 profiles
- `GET /api/profiles/{name}` - 获取单个 profile
- `GET /api/profiles/{name}/status` - 检查运行状态

### Groups
- `GET /api/groups/` - 获取所有群组
- `POST /api/groups/` - 创建新群组
- `GET /api/groups/{id}` - 获取群组详情
- `PUT /api/groups/{id}` - 更新群组
- `DELETE /api/groups/{id}` - 删除群组
- `POST /api/groups/{id}/members` - 添加成员
- `DELETE /api/groups/{id}/members/{name}` - 移除成员

### WebSocket
- `ws://localhost:19000/ws` - WebSocket 连接

## 使用说明

1. **创建群组**: 点击侧边栏 "+" 按钮,输入名称并选择成员
2. **发送消息**: 在聊天输入框输入消息并发送
3. **查看响应**: Agents 会自动回复,消息以流式方式显示
4. **开始会议**: 点击"开始会议"按钮,选择主持 agent 和议题
5. **结束会议**: 点击"结束会议"按钮退出会议模式

## 注意事项

1. 确保 WSL Ubuntu-24.04 已安装且可访问
2. 确保 `/home/jim/.hermes/profiles` 目录存在且有读取权限
3. 各 agent 的 Gateway 需要预先启动
4. 后端通过 WSL 文件系统路径直接读取配置文件

## 故障排查

详见 [STARTUP.md](STARTUP.md)

## License

MIT
