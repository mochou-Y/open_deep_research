#!/usr/bin/env python3
"""
SQLite 文档知识库 MCP 服务器

提供文档存储、搜索和管理功能，支持全文检索。
可作为 MCP 服务器与 Open Deep Research 集成。
"""

import asyncio
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource,
    TextContent,
    Tool,
    ImageContent,
    EmbeddedResource,
)

# 配置
DB_PATH = Path(__file__).parent / "knowledge.db"

# 创建 MCP 服务器实例
server = Server("sqlite-knowledge-base")


def get_db_connection() -> sqlite3.Connection:
    """获取数据库连接，启用外键和行工厂。"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_database():
    """初始化数据库表结构。"""
    conn = get_db_connection()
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
    conn.close()


# ==================== MCP 工具定义 ====================

@server.list_tools()
async def list_tools() -> list[Tool]:
    """返回可用的 MCP 工具列表。"""
    return [
        Tool(
            name="search_documents",
            description="""搜索知识库中的文档。

支持全文搜索和关键词匹配，返回匹配度最高的文档列表。

使用场景：
- 查找特定主题的文档
- 搜索包含特定关键词的内容
- 按分类筛选文档

参数：
- query: 搜索关键词或短语
- limit: 返回结果数量限制（默认10）
- category: 可选，按分类筛选

返回：匹配的文档列表，包含标题、摘要和匹配度。""",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词或短语"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "返回结果数量限制",
                        "default": 10
                    },
                    "category": {
                        "type": "string",
                        "description": "可选，按分类筛选"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_document",
            description="""获取文档的完整内容。

根据文档ID获取完整的文档内容，包括标题、正文、分类、标签等信息。

参数：
- doc_id: 文档ID

返回：文档完整内容。""",
            inputSchema={
                "type": "object",
                "properties": {
                    "doc_id": {
                        "type": "integer",
                        "description": "文档ID"
                    }
                },
                "required": ["doc_id"]
            }
        ),
        Tool(
            name="list_documents",
            description="""列出知识库中的所有文档。

获取文档列表，可选择按分类筛选。

参数：
- category: 可选，按分类筛选
- limit: 返回数量限制（默认50）

返回：文档摘要列表。""",
            inputSchema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "可选，按分类筛选"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "返回数量限制",
                        "default": 50
                    }
                }
            }
        ),
        Tool(
            name="add_document",
            description="""添加新文档到知识库。

将新文档存入知识库，支持设置分类和标签。

参数：
- title: 文档标题
- content: 文档内容
- category: 文档分类（默认'general'）
- tags: 标签列表（JSON数组字符串）
- source: 可选，文档来源

返回：新文档的ID。""",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "文档标题"
                    },
                    "content": {
                        "type": "string",
                        "description": "文档内容"
                    },
                    "category": {
                        "type": "string",
                        "description": "文档分类",
                        "default": "general"
                    },
                    "tags": {
                        "type": "string",
                        "description": "标签列表，JSON数组格式",
                        "default": "[]"
                    },
                    "source": {
                        "type": "string",
                        "description": "文档来源"
                    }
                },
                "required": ["title", "content"]
            }
        ),
        Tool(
            name="delete_document",
            description="""从知识库删除文档。

根据文档ID删除指定文档。

参数：
- doc_id: 要删除的文档ID

返回：删除结果。""",
            inputSchema={
                "type": "object",
                "properties": {
                    "doc_id": {
                        "type": "integer",
                        "description": "要删除的文档ID"
                    }
                },
                "required": ["doc_id"]
            }
        ),
        Tool(
            name="get_categories",
            description="""获取所有文档分类列表。

返回知识库中所有已使用的分类及其文档数量。

返回：分类列表和统计信息。""",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="get_stats",
            description="""获取知识库统计信息。

返回文档总数、分类数量、标签统计等信息。

返回：统计信息。""",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
    """执行 MCP 工具调用。"""

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        if name == "search_documents":
            query = arguments.get("query", "")
            limit = arguments.get("limit", 10)
            category = arguments.get("category")

            # 使用 FTS5 全文搜索
            if category:
                cursor.execute("""
                    SELECT d.id, d.title, d.category, d.tags,
                           snippet(documents_fts, 1, '>>>', '<<<', '...', 20) as snippet,
                           documents_fts.rank
                    FROM documents_fts
                    JOIN documents d ON documents_fts.rowid = d.id
                    WHERE documents_fts MATCH ? AND d.category = ?
                    ORDER BY documents_fts.rank
                    LIMIT ?
                """, (query, category, limit))
            else:
                cursor.execute("""
                    SELECT d.id, d.title, d.category, d.tags,
                           snippet(documents_fts, 1, '>>>', '<<<', '...', 20) as snippet,
                           documents_fts.rank
                    FROM documents_fts
                    JOIN documents d ON documents_fts.rowid = d.id
                    WHERE documents_fts MATCH ?
                    ORDER BY documents_fts.rank
                    LIMIT ?
                """, (query, limit))

            results = cursor.fetchall()

            output = f"搜索结果：'{query}'\n"
            output += f"找到 {len(results)} 条记录\n\n"

            for i, row in enumerate(results, 1):
                output += f"--- 结果 {i} ---\n"
                output += f"ID: {row['id']}\n"
                output += f"标题: {row['title']}\n"
                output += f"分类: {row['category']}\n"
                output += f"标签: {row['tags']}\n"
                output += f"摘要: {row['snippet']}\n\n"

            conn.close()
            return [TextContent(type="text", text=output)]

        elif name == "get_document":
            doc_id = arguments.get("doc_id")

            cursor.execute("""
                SELECT id, title, content, category, tags, source, created_at, updated_at
                FROM documents
                WHERE id = ?
            """, (doc_id,))

            row = cursor.fetchone()
            conn.close()

            if not row:
                return [TextContent(type="text", text=f"错误：未找到ID为 {doc_id} 的文档")]

            output = f"文档详情\n"
            output += f"=" * 50 + "\n"
            output += f"ID: {row['id']}\n"
            output += f"标题: {row['title']}\n"
            output += f"分类: {row['category']}\n"
            output += f"标签: {row['tags']}\n"
            output += f"来源: {row['source'] or '未知'}\n"
            output += f"创建时间: {row['created_at']}\n"
            output += f"更新时间: {row['updated_at']}\n"
            output += f"\n内容:\n{row['content']}\n"

            return [TextContent(type="text", text=output)]

        elif name == "list_documents":
            category = arguments.get("category")
            limit = arguments.get("limit", 50)

            if category:
                cursor.execute("""
                    SELECT id, title, category, tags, created_at
                    FROM documents
                    WHERE category = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (category, limit))
            else:
                cursor.execute("""
                    SELECT id, title, category, tags, created_at
                    FROM documents
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (limit,))

            rows = cursor.fetchall()
            conn.close()

            output = f"文档列表 (共 {len(rows)} 条)\n"
            output += "=" * 50 + "\n\n"

            for row in rows:
                output += f"[{row['id']}] {row['title']}\n"
                output += f"    分类: {row['category']} | 标签: {row['tags']} | {row['created_at']}\n\n"

            return [TextContent(type="text", text=output)]

        elif name == "add_document":
            title = arguments.get("title")
            content = arguments.get("content")
            category = arguments.get("category", "general")
            tags = arguments.get("tags", "[]")
            source = arguments.get("source")

            cursor.execute("""
                INSERT INTO documents (title, content, category, tags, source)
                VALUES (?, ?, ?, ?, ?)
            """, (title, content, category, tags, source))

            doc_id = cursor.lastrowid
            conn.commit()
            conn.close()

            return [TextContent(type="text", text=f"文档添加成功！\nID: {doc_id}\n标题: {title}")]

        elif name == "delete_document":
            doc_id = arguments.get("doc_id")

            # 先获取文档信息
            cursor.execute("SELECT title FROM documents WHERE id = ?", (doc_id,))
            row = cursor.fetchone()

            if not row:
                conn.close()
                return [TextContent(type="text", text=f"错误：未找到ID为 {doc_id} 的文档")]

            title = row['title']
            cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            conn.commit()
            conn.close()

            return [TextContent(type="text", text=f"文档删除成功！\nID: {doc_id}\n标题: {title}")]

        elif name == "get_categories":
            cursor.execute("""
                SELECT category, COUNT(*) as count
                FROM documents
                GROUP BY category
                ORDER BY count DESC
            """)

            rows = cursor.fetchall()
            conn.close()

            output = "文档分类统计\n"
            output += "=" * 30 + "\n\n"

            for row in rows:
                output += f"- {row['category']}: {row['count']} 篇文档\n"

            return [TextContent(type="text", text=output)]

        elif name == "get_stats":
            # 文档总数
            cursor.execute("SELECT COUNT(*) as total FROM documents")
            total_docs = cursor.fetchone()['total']

            # 分类数
            cursor.execute("SELECT COUNT(DISTINCT category) as count FROM documents")
            total_categories = cursor.fetchone()['count']

            # 最大文档
            cursor.execute("SELECT title FROM documents ORDER BY length(content) DESC LIMIT 1")
            longest = cursor.fetchone()

            # 最近文档
            cursor.execute("SELECT title, created_at FROM documents ORDER BY created_at DESC LIMIT 1")
            newest = cursor.fetchone()

            conn.close()

            output = "知识库统计信息\n"
            output += "=" * 30 + "\n\n"
            output += f"文档总数: {total_docs}\n"
            output += f"分类数量: {total_categories}\n"
            if longest:
                output += f"最长文档: {longest['title']}\n"
            if newest:
                output += f"最新文档: {newest['title']} ({newest['created_at']})\n"

            return [TextContent(type="text", text=output)]

        else:
            return [TextContent(type="text", text=f"未知工具: {name}")]

    except Exception as e:
        return [TextContent(type="text", text=f"错误: {str(e)}")]


# ==================== MCP 资源定义 ====================

@server.list_resources()
async def list_resources() -> list[Resource]:
    """返回可用的 MCP 资源列表。"""
    return [
        Resource(
            uri="knowledge://stats",
            name="知识库统计",
            description="获取知识库的整体统计信息",
            mimeType="application/json"
        ),
        Resource(
            uri="knowledge://categories",
            name="分类列表",
            description="获取所有文档分类",
            mimeType="application/json"
        )
    ]


@server.read_resource()
async def read_resource(uri: str) -> str:
    """读取 MCP 资源。"""
    if uri == "knowledge://stats":
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as total FROM documents")
        total = cursor.fetchone()['total']
        conn.close()
        return json.dumps({"total_documents": total})

    elif uri == "knowledge://categories":
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT category FROM documents")
        categories = [row['category'] for row in cursor.fetchall()]
        conn.close()
        return json.dumps({"categories": categories})

    else:
        raise ValueError(f"未知资源: {uri}")


# ==================== 主函数 ====================

async def main():
    """启动 MCP 服务器。"""
    # 确保数据库已初始化
    init_database()

    # 启动 stdio 服务器
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
