# 🔌 MCP Tool Demo — Model Context Protocol Server

> **A production-ready implementation of the Model Context Protocol (MCP) that bridges LLMs with real-time external data sources.**  
> Built on the same pattern used at the State of Florida to give AI agents live, grounded access to government data repositories — eliminating hallucination from context drift.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green.svg)](https://fastapi.tiangolo.com)
[![MCP](https://img.shields.io/badge/Protocol-MCP-purple.svg)](https://modelcontextprotocol.io)

---

## 🤔 What is MCP?

**Model Context Protocol (MCP)** is a standardized protocol that allows LLMs to discover and call external tools at runtime. Instead of hardcoding tool integrations, MCP enables:

- **Dynamic tool discovery** — LLM asks "what tools are available?" at runtime
- **Structured tool execution** — LLM provides typed parameters, server validates and executes
- **Real-time grounding** — LLM gets live data instead of relying on training knowledge
- **Auditability** — every tool call is logged with session context

```
Without MCP:                          With MCP:
─────────────────────────────         ──────────────────────────────────
LLM: "The customer's plan is          LLM → MCP: get_customer_data({id})
     probably Enterprise..."          MCP → CRM: live API call
     (hallucination risk)             MCP → LLM: {plan: "Enterprise", ...}
                                      LLM: "Your current plan is Enterprise"
                                           (grounded in real data ✅)
```

---

## 🏗️ Architecture

```
LLM / AI Agent
      │
      │ 1. GET /mcp/tools  (discover available tools)
      │ 2. POST /mcp/tools/call  (execute tool with params)
      ▼
┌─────────────────────────────────────┐
│           MCP Server                 │
│  ┌─────────────────────────────┐    │
│  │       Tool Registry         │    │
│  │  • get_customer_data        │    │
│  │  • search_knowledge_base    │    │
│  │  • get_system_status        │    │
│  │  • create_ticket            │    │
│  └──────────┬──────────────────┘    │
│             │  Tool Handlers        │
│             ▼                       │
│  ┌─────────────────────────────┐    │
│  │    Integration Layer        │    │
│  │  • CRM API                  │    │
│  │  • Vector DB / KB           │    │
│  │  • Status Monitor           │    │
│  │  • Ticketing System         │    │
│  └─────────────────────────────┘    │
│  Audit Log → MongoDB                │
└─────────────────────────────────────┘
```

---

## 🚀 Quick Start

```bash
git clone https://github.com/arshadshaikk/mcp-tool-demo
cd mcp-tool-demo

pip install -r requirements.txt
uvicorn server.app.main:app --reload

# Explore the API:
open http://localhost:8000/docs
```

---

## 📡 API Reference

### Discover Tools
```http
GET /mcp/tools
```
Returns all registered tools with their schemas — called by LLM on session start.

### Execute Tool
```http
POST /mcp/tools/call
Content-Type: application/json

{
  "tool_name": "get_customer_data",
  "parameters": {
    "customer_id": "CUST-98765"
  },
  "session_id": "sess_abc123"
}
```

**Response:**
```json
{
  "tool_name": "get_customer_data",
  "result": {
    "customer_id": "CUST-98765",
    "name": "Jane Doe",
    "account_status": "active",
    "plan": "Enterprise",
    "open_tickets": 2
  },
  "success": true,
  "timestamp": "2026-03-16T14:32:00Z"
}
```

---

## 🔧 Adding a New Tool

1. Define the tool schema in `TOOL_REGISTRY`
2. Implement the handler function
3. Register handler in `TOOL_HANDLERS`

```python
# 1. Add to TOOL_REGISTRY
TOOL_REGISTRY["get_inventory"] = MCPTool(
    name="get_inventory",
    description="Check real-time product inventory levels",
    parameters={
        "product_id": MCPToolParameter(type="string", description="Product SKU"),
    },
)

# 2. Implement handler
async def handle_get_inventory(params: dict) -> dict:
    # Call your real inventory API here
    response = await inventory_api.get(params["product_id"])
    return response.json()

# 3. Register
TOOL_HANDLERS["get_inventory"] = handle_get_inventory
```

---

## 🔗 LangChain Integration

```python
from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_openai_tools_agent
from app.client.mcp_client import MCPToolkit

# Load tools from MCP server
toolkit = MCPToolkit(server_url="http://localhost:8000")
tools = await toolkit.get_tools()

llm = ChatOpenAI(model="gpt-4o", temperature=0)
agent = create_openai_tools_agent(llm, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools)

result = await executor.ainvoke({
    "input": "What is the current status of the payment gateway and when was the last incident?"
})
```

---

## 👤 Author

**Arshad Shaik** — Senior Python / GenAI Developer  
📧 arshadshaikk01@gmail.com | 🔗 [LinkedIn](https://linkedin.com/in/arshadshaikk)
