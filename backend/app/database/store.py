import sqlite3
import json
import uuid
import os
from typing import List, Optional, Dict
from datetime import datetime
from pathlib import Path
from ..models import Group, Message, MeetingOutcome, TaskItem
from ..config import settings


class PersistentStore:
    """SQLite 持久化数据存储"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = settings.DATABASE_PATH
        
        # 确保目录存在
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
        
        self.db_path = db_path
        self._init_database()

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_database(self):
        """初始化数据库表"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 创建群组表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS groups (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                members TEXT DEFAULT '[]',
                host_agent TEXT,
                mode TEXT DEFAULT 'discussion',
                created_at TEXT NOT NULL
            )
        ''')
        
        # 创建消息表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                sender TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                is_streaming INTEGER DEFAULT 0,
                metadata TEXT DEFAULT '{}',
                FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE
            )
        ''')
        
        # 创建索引
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_group_id ON messages(group_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp)')

        # 创建会议结果表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS meeting_outcomes (
                id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                meeting_topic TEXT NOT NULL,
                host_agent TEXT NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT NOT NULL,
                minutes TEXT DEFAULT '',
                decisions TEXT DEFAULT '[]',
                todos TEXT DEFAULT '[]',
                risks TEXT DEFAULT '[]',
                open_issues TEXT DEFAULT '[]',
                FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE
            )
        ''')

        # 创建待办任务表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                meeting_id TEXT,
                assignee TEXT NOT NULL,
                description TEXT NOT NULL,
                deadline TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL,
                completed_at TEXT,
                result TEXT DEFAULT '',
                FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE
            )
        ''')

        cursor.execute('CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON tasks(assignee)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)')

        conn.commit()
        conn.close()

    def create_group(self, name: str, description: str = "", members: List[str] = None) -> Group:
        """创建新群组"""
        group_id = str(uuid.uuid4())
        created_at = datetime.now().isoformat()
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO groups (id, name, description, members, created_at, mode)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (group_id, name, description, json.dumps(members or []), created_at, 'discussion'))
        
        conn.commit()
        conn.close()
        
        return Group(
            id=group_id,
            name=name,
            description=description,
            members=members or [],
            created_at=datetime.fromisoformat(created_at)
        )

    def get_group(self, group_id: str) -> Optional[Group]:
        """获取群组"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM groups WHERE id = ?', (group_id,))
        row = cursor.fetchone()
        
        conn.close()
        
        if not row:
            return None
        
        return self._row_to_group(row)

    def get_all_groups(self) -> List[Group]:
        """获取所有群组"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM groups ORDER BY created_at DESC')
        rows = cursor.fetchall()
        
        conn.close()
        
        return [self._row_to_group(row) for row in rows]

    def update_group(self, group_id: str, **kwargs) -> Optional[Group]:
        """更新群组"""
        if not kwargs:
            return self.get_group(group_id)
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 检查群组是否存在
        cursor.execute('SELECT * FROM groups WHERE id = ?', (group_id,))
        if not cursor.fetchone():
            conn.close()
            return None
        
        # 构建更新语句
        update_fields = []
        values = []
        
        for key, value in kwargs.items():
            if key == 'members':
                update_fields.append('members = ?')
                values.append(json.dumps(value))
            elif key == 'created_at':
                update_fields.append('created_at = ?')
                values.append(value.isoformat() if isinstance(value, datetime) else value)
            else:
                update_fields.append(f'{key} = ?')
                values.append(value)
        
        if update_fields:
            values.append(group_id)
            cursor.execute(f'UPDATE groups SET {", ".join(update_fields)} WHERE id = ?', values)
            conn.commit()
        
        conn.close()
        return self.get_group(group_id)

    def delete_group(self, group_id: str) -> bool:
        """删除群组（包括所有消息）"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 先删除消息
        cursor.execute('DELETE FROM messages WHERE group_id = ?', (group_id,))
        # 再删除群组
        cursor.execute('DELETE FROM groups WHERE id = ?', (group_id,))
        
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        
        return deleted

    def add_member(self, group_id: str, profile_name: str) -> Optional[Group]:
        """添加成员"""
        group = self.get_group(group_id)
        if not group:
            return None
        
        if profile_name not in group.members:
            group.members.append(profile_name)
            self.update_group(group_id, members=group.members)
        
        return self.get_group(group_id)

    def remove_member(self, group_id: str, profile_name: str) -> Optional[Group]:
        """移除成员"""
        group = self.get_group(group_id)
        if not group:
            return None
        
        if profile_name in group.members:
            group.members.remove(profile_name)
            self.update_group(group_id, members=group.members)
        
        return self.get_group(group_id)

    def add_message(self, group_id: str, message: Message) -> Optional[Group]:
        """添加消息"""
        # 确保群组存在
        if not self.get_group(group_id):
            return None
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO messages (id, group_id, sender, role, content, timestamp, is_streaming, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            message.id,
            group_id,
            message.sender,
            message.role,
            message.content,
            message.timestamp.isoformat(),
            1 if message.is_streaming else 0,
            json.dumps(message.metadata)
        ))
        
        conn.commit()
        conn.close()
        
        return self.get_group(group_id)

    def get_messages(self, group_id: str, limit: int = 100) -> List[Message]:
        """获取群组消息"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM messages 
            WHERE group_id = ? 
            ORDER BY timestamp ASC 
            LIMIT ?
        ''', (group_id, limit))
        rows = cursor.fetchall()
        
        conn.close()
        
        messages = []
        for row in rows:
            messages.append(Message(
                id=row['id'],
                group_id=row['group_id'],
                sender=row['sender'],
                role=row['role'],
                content=row['content'],
                timestamp=datetime.fromisoformat(row['timestamp']),
                is_streaming=bool(row['is_streaming']),
                metadata=json.loads(row['metadata'])
            ))
        
        return messages

    def _row_to_group(self, row: sqlite3.Row) -> Group:
        """将数据库行转换为 Group 对象"""
        return Group(
            id=row['id'],
            name=row['name'],
            description=row['description'] or '',
            members=json.loads(row['members']) if row['members'] else [],
            host_agent=row['host_agent'],
            mode=row['mode'] or 'discussion',
            created_at=datetime.fromisoformat(row['created_at']),
            messages=self.get_messages(row['id'])
        )

    # ====== 会议结果 ======

    def save_meeting_outcome(self, outcome: MeetingOutcome):
        """保存会议结果"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO meeting_outcomes (id, group_id, meeting_topic, host_agent, started_at, ended_at, minutes, decisions, todos, risks, open_issues)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            outcome.id,
            outcome.group_id,
            outcome.meeting_topic,
            outcome.host_agent,
            outcome.started_at.isoformat(),
            outcome.ended_at.isoformat(),
            outcome.minutes,
            json.dumps(outcome.decisions, ensure_ascii=False),
            json.dumps(outcome.todos, ensure_ascii=False),
            json.dumps(outcome.risks, ensure_ascii=False),
            json.dumps(outcome.open_issues, ensure_ascii=False)
        ))
        conn.commit()
        conn.close()

    def get_meeting_outcomes(self, group_id: str) -> List[MeetingOutcome]:
        """获取群组的所有会议结果"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM meeting_outcomes WHERE group_id = ? ORDER BY ended_at DESC', (group_id,))
        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_meeting_outcome(row) for row in rows]

    def _row_to_meeting_outcome(self, row: sqlite3.Row) -> MeetingOutcome:
        return MeetingOutcome(
            id=row['id'],
            group_id=row['group_id'],
            meeting_topic=row['meeting_topic'],
            host_agent=row['host_agent'],
            started_at=datetime.fromisoformat(row['started_at']),
            ended_at=datetime.fromisoformat(row['ended_at']),
            minutes=row['minutes'],
            decisions=json.loads(row['decisions']),
            todos=json.loads(row['todos']),
            risks=json.loads(row['risks']),
            open_issues=json.loads(row['open_issues'])
        )

    # ====== 待办任务 ======

    def create_task(self, group_id: str, assignee: str, description: str, deadline: str = None, meeting_id: str = None) -> TaskItem:
        """创建待办任务"""
        task = TaskItem(
            group_id=group_id,
            meeting_id=meeting_id,
            assignee=assignee,
            description=description,
            deadline=deadline
        )
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO tasks (id, group_id, meeting_id, assignee, description, deadline, status, created_at, completed_at, result)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            task.id, group_id, meeting_id, assignee, description, deadline,
            task.status, task.created_at.isoformat(), None, ''
        ))
        conn.commit()
        conn.close()
        return task

    def get_pending_tasks(self, assignee: str = None) -> List[TaskItem]:
        """获取待办任务"""
        conn = self._get_connection()
        cursor = conn.cursor()

        if assignee:
            cursor.execute('SELECT * FROM tasks WHERE assignee = ? AND status != ? ORDER BY created_at DESC',
                          (assignee, 'completed'))
        else:
            cursor.execute('SELECT * FROM tasks WHERE status != ? ORDER BY created_at DESC', ('completed',))

        rows = cursor.fetchall()
        conn.close()
        return [self._row_to_task(row) for row in rows]

    def update_task_status(self, task_id: str, status: str, result: str = ""):
        """更新任务状态"""
        conn = self._get_connection()
        cursor = conn.cursor()
        completed_at = datetime.now().isoformat() if status == 'completed' else None
        cursor.execute('UPDATE tasks SET status = ?, result = ?, completed_at = ? WHERE id = ?',
                      (status, result, completed_at, task_id))
        conn.commit()
        conn.close()

    def _row_to_task(self, row: sqlite3.Row) -> TaskItem:
        return TaskItem(
            id=row['id'],
            group_id=row['group_id'],
            meeting_id=row['meeting_id'],
            assignee=row['assignee'],
            description=row['description'],
            deadline=row['deadline'],
            status=row['status'],
            created_at=datetime.fromisoformat(row['created_at']),
            completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None,
            result=row['result']
        )


# 全局单例
store = PersistentStore()
