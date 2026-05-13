# Open Deep Research 知识库示例文档

## 项目概述

Open Deep Research 是一个开源的深度研究代理，可以自动完成复杂的研究任务。

## 主要特性

- **多模型支持**: 支持 OpenAI、Anthropic、Google 等多种模型
- **MCP 集成**: 支持 Model Context Protocol，可以连接各种数据源
- **并发研究**: 支持多个研究单元并行工作
- **灵活配置**: 可以通过 UI 或代码灵活配置

## 配置说明

在 `.env` 文件中配置 API 密钥：

```
OPENAI_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here
```

## MCP 配置

可以通过以下方式配置 MCP 服务器：

1. 在 LangGraph Studio 中配置
2. 通过环境变量配置
3. 通过代码配置

### 示例配置

```json
{
  "mcp_config": {
    "url": "http://localhost:3000/mcp",
    "tools": ["search_documents", "get_document"],
    "auth_required": false
  }
}
```

## 常用命令

```bash
# 启动开发服务器
uvx langgraph dev

# 运行评估
python tests/run_evaluate.py

# 代码检查
ruff check
```

## 文档标签

["示例", "配置", "入门"]