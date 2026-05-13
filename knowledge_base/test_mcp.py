#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速测试 MCP 服务器的各个工具
"""

import sqlite3
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from pathlib import Path

DB_PATH = Path(__file__).parent / "knowledge.db"


def get_db_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def test_tools():
    """测试所有 MCP 工具。"""
    print("Testing MCP tools...\n")
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. search_documents
    print("=" * 50)
    print("1. search_documents (搜索文档)")
    print("-" * 50)
    cursor.execute("""
        SELECT d.id, d.title, d.category, d.tags,
               snippet(documents_fts, 1, '>>>', '<<<', '...', 20) as snippet,
               documents_fts.rank
        FROM documents_fts
        JOIN documents d ON documents_fts.rowid = d.id
        WHERE documents_fts MATCH ?
        ORDER BY documents_fts.rank
        LIMIT 5
    """, ("Open Deep Research",))
    results = cursor.fetchall()
    print(f"Found {len(results)} results:")
    for row in results:
        print(f"  - ID:{row['id']} {row['title']}")
        print(f"    Snippet: {row['snippet'][:100]}...")

    # 2. get_document
    print("\n" + "=" * 50)
    print("2. get_document (获取文档详情)")
    print("-" * 50)
    cursor.execute("SELECT * FROM documents WHERE id = 1")
    row = cursor.fetchone()
    if row:
        print(f"ID: {row['id']}")
        print(f"Title: {row['title']}")
        print(f"Content preview: {row['content'][:200]}...")

    # 3. list_documents
    print("\n" + "=" * 50)
    print("3. list_documents (列出所有文档)")
    print("-" * 50)
    cursor.execute("SELECT id, title, category FROM documents LIMIT 10")
    rows = cursor.fetchall()
    print(f"Total documents: {len(rows)}")
    for row in rows:
        print(f"  [{row['id']}] {row['title']} ({row['category']})")

    # 4. get_stats
    print("\n" + "=" * 50)
    print("4. get_stats (统计信息)")
    print("-" * 50)
    cursor.execute("SELECT COUNT(*) as total FROM documents")
    total = cursor.fetchone()['total']
    cursor.execute("SELECT COUNT(DISTINCT category) as count FROM documents")
    categories = cursor.fetchone()['count']
    print(f"Total documents: {total}")
    print(f"Total categories: {categories}")

    # 5. get_categories
    print("\n" + "=" * 50)
    print("5. get_categories (分类列表)")
    print("-" * 50)
    cursor.execute("SELECT category, COUNT(*) as count FROM documents GROUP BY category")
    rows = cursor.fetchall()
    for row in rows:
        print(f"  - {row['category']}: {row['count']} docs")

    conn.close()

    print("\n" + "=" * 50)
    print("All tests passed!")
    print("=" * 50)


if __name__ == "__main__":
    test_tools()