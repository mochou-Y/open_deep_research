#!/usr/bin/env python3
"""
初始化 SQLite 知识库数据库

创建必要的表结构和索引。
"""

import sqlite3
from pathlib import Path

# 配置
DB_PATH = Path(__file__).parent.parent / "knowledge.db"


def init_database():
    """初始化数据库表结构。"""
    print(f"初始化数据库: {DB_PATH}")

    # 确保目录存在
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    # 创建文档表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT DEFAULT 'general',
            tags TEXT DEFAULT '[]',
            source TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 创建分类表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            parent_id INTEGER REFERENCES categories(id),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 创建索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_docs_category ON documents(category)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_docs_created ON documents(created_at)")

    # 创建全文搜索虚拟表（SQLite FTS5）
    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts USING fts5(
            title,
            content,
            category,
            tags,
            content='documents',
            content_rowid='id'
        )
    """)

    # 创建触发器：插入时同步到 FTS
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS documents_ai AFTER INSERT ON documents BEGIN
            INSERT INTO documents_fts(rowid, title, content, category, tags)
            VALUES (new.id, new.title, new.content, new.category, new.tags);
        END
    """)

    # 创建触发器：删除时同步到 FTS
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS documents_ad AFTER DELETE ON documents BEGIN
            INSERT INTO documents_fts(documents_fts, rowid, title, content, category, tags)
            VALUES('delete', old.id, old.title, old.content, old.category, old.tags);
        END
    """)

    # 创建触发器：更新时同步到 FTS
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS documents_au AFTER UPDATE ON documents BEGIN
            INSERT INTO documents_fts(documents_fts, rowid, title, content, category, tags)
            VALUES('delete', old.id, old.title, old.content, old.category, old.tags);
            INSERT INTO documents_fts(rowid, title, content, category, tags)
            VALUES (new.id, new.title, new.content, new.category, new.tags);
        END
    """)

    conn.commit()

    # 验证表结构
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    print(f"\n已创建的表:")
    for table in tables:
        print(f"  - {table[0]}")

    cursor.execute("SELECT name FROM sqlite_master WHERE type='trigger'")
    triggers = cursor.fetchall()
    if triggers:
        print(f"\n已创建的触发器:")
        for trigger in triggers:
            print(f"  - {trigger[0]}")

    conn.close()
    print("\n数据库初始化完成！")


if __name__ == "__main__":
    init_database()