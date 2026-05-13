# Open Deep Research MCP 配置

## 已配置的本地知识库 MCP

### 1. 配置信息

```json
{
  "mcp_config": {
    "url": "stdio://python knowledge_base/mcp_server.py",
    "tools": [
      "search_documents",
      "get_document",
      "list_documents",
      "get_categories",
      "get_stats",
      "add_document",
      "delete_document"
    ],
    "auth_required": false
  },
  "mcp_prompt": "查询内部文档时优先使用 search_documents 工具搜索知识库。支持全文搜索和关键词匹配。获取文档详情使用 get_document 工具。"
}
```

### 2. 在 LangGraph Studio 中配置

1. 启动 Open Deep Research：`uvx langgraph dev`
2. 打开 LangGraph Studio UI
3. 在 "Manage Assistants" 中配置：
   - **mcp_config.url**: `stdio://python knowledge_base/mcp_server.py`
   - **mcp_config.tools**: `["search_documents", "get_document", "list_documents"]`
   - **mcp_prompt**: `查询内部文档时优先使用 search_documents 工具`

### 3. 本地测试 MCP 服务器

```bash
# 测试 MCP 服务器
cd knowledge_base
python test_mcp.py

# 或直接启动 MCP 服务器（stdio 模式）
python mcp_server.py
```

### 4. 添加更多文档

```bash
# 导入文档目录
python scripts/import_documents.py --dir ./documents --category "技术文档"

# 导入单个文件
python scripts/import_documents.py --file ./my_doc.md --category "笔记"

# 列出待导入文件（不导入）
python scripts/import_documents.py --dir ./documents --list-only
```

### 5. 可用工具说明

| 工具 | 用途 | 示例 |
|------|------|------|
| `search_documents` | 全文搜索知识库 | `query: "如何配置MCP"` |
| `get_document` | 获取完整文档内容 | `doc_id: 1` |
| `list_documents` | 列出所有文档 | `category: "技术文档"` |
| `add_document` | 添加新文档 | `title: "新文档", content: "内容..."` |
| `delete_document` | 删除文档 | `doc_id: 5` |
| `get_categories` | 查看所有分类 | - |
| `get_stats` | 知识库统计 | - |

### 6. 数据库位置

- 数据库文件：`knowledge_base/knowledge.db`
- 文档目录：`knowledge_base/documents/`

### 7. 目录结构

```
open_deep_research/
├── knowledge_base/
│   ├── mcp_server.py          # MCP 服务器主程序
│   ├── knowledge.db           # SQLite 数据库
│   ├── test_mcp.py            # 测试脚本
│   ├── documents/             # 文档目录
│   │   └── sample_doc.md
│   ├── scripts/
│   │   ├── init_knowledge_base.py
│   │   └── import_documents.py
│   └── README.md
└── ...
```