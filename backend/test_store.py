#!/usr/bin/env python3
import sys
sys.path.insert(0, '/home/user/groupchat/backend')

from app.database.store import store

print("=" * 50)
print("  SQLite 持久化存储测试 (WSL)")
print("=" * 50)
print()
print(f"数据库路径: {store.db_path}")
print(f"已有群组数: {len(store.get_all_groups())}")
print()

# 测试创建群组
print("[1] 测试创建群组...")
group = store.create_group(name='WSL测试群', description='WSL环境持久化测试')
print(f"    创建成功! 群组ID: {group.id}")

# 测试添加消息
print("[2] 测试添加消息...")
from app.models import Message
msg = Message(
    group_id=group.id,
    sender="user",
    role="user",
    content="这是 WSL 环境下的测试消息"
)
store.add_message(group.id, msg)
print(f"    消息添加成功!")

# 验证数据持久化
print("[3] 验证数据...")
groups = store.get_all_groups()
print(f"    数据库中现有 {len(groups)} 个群组")
for g in groups:
    print(f"    - {g.name} ({len(g.messages)} 条消息)")

print()
print("=" * 50)
print("  测试完成! 请重启服务验证数据持久化")
print("=" * 50)
