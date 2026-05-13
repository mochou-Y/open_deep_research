# SQLite 文档知识库 MCP 服务器

本目录包含一个本地文档知识库 MCP 服务器，可与 Open Deep Research 集成。

## 快速开始

### 1. 安装依赖

```bash
# 安装 MCP SDK
pip install mcp sqlite3

# 或使用 uv
uv pip install mcp
```

### 2. 初始化知识库

```bash
# 创建数据库和表结构
python scripts/init_knowledge_base.py

# 导入文档（支持 txt, md, json 格式）
python scripts/import_documents.py --dir ./documents
```

### 3. 启动 MCP 服务器

```bash
# stdio 模式（推荐）
python mcp_server.py

# 或使用 npx（需要 Node.js）
npx -y @modelcontextprotocol/server-sqlite --db-path ./knowledge.db
```

### 4. 配置 Open Deep Research

在 LangGraph Studio 中配置：

```json
{
  "mcp_config": {
    "url": "stdio://python mcp_server.py",
    "tools": ["search_documents", "get_document", "list_documents"],
    "auth_required": false
  },
  "mcp_prompt": "查询内部文档时优先使用 search_documents 工具。支持关键词和语义搜索。"
}
```

## 目录结构

```
knowledge_base/
├── mcp_server.py          # MCP 服务器主程序
├── knowledge.db           # SQLite 数据库文件
├── documents/             # 待导入的文档目录
│   ├── doc1.md
│   ├── doc2.txt
│   └── ...
├── scripts/
│   ├── init_knowledge_base.py   # 初始化数据库
│   └── import_documents.py      # 批量导入文档
└── README.md
```

## 可用工具

| 工具名 | 说明 | 参数 |
|--------|------|------|
| `search_documents` | 搜索文档 | `query`: 搜索关键词, `limit`: 返回数量 |
| `get_document` | 获取文档详情 | `doc_id`: 文档ID |
| `list_documents` | 列出所有文档 | `category`: 可选分类筛选 |
| `add_document` | 添加新文档 | `title`, `content`, `category`, `tags` |
| `delete_document` | 删除文档 | `doc_id`: 文档ID |

## 数据库结构

```sql
-- 文档表
CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT,
    tags TEXT,           -- JSON 数组
    source TEXT,         -- 来源路径
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 全文搜索索引
CREATE VIRTUAL TABLE documents_fts USING fts5(
    title,
    content,
    tags,
    content='documents',
    content_rowid='id'
);
```
