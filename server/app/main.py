"""
MCP Tool Demo — Model Context Protocol Server
Bridges LLMs with real-time external data sources.
Implements the MCP specification for tool discovery and execution.
"""

import asyncio
import json
import logging
from typing import Any, Dict, List
from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

app = FastAPI(
    title="MCP Server — Data Bridge",
    description="Model Context Protocol server providing LLMs with real-time data access",
    version="1.0.0",
)


# ── MCP Protocol Models ────────────────────────────────────────────────────

class MCPToolParameter(BaseModel):
    type: str
    description: str
    required: bool = True
    enum: List[str] = []


class MCPTool(BaseModel):
    name: str
    description: str
    parameters: Dict[str, MCPToolParameter]


class MCPToolCallRequest(BaseModel):
    tool_name: str
    parameters: Dict[str, Any]
    session_id: str


class MCPToolCallResponse(BaseModel):
    tool_name: str
    result: Any
    success: bool
    error: str = ""
    timestamp: str = ""

    def __init__(self, **data):
        super().__init__(**data)
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat() + "Z"


# ── Tool Registry ──────────────────────────────────────────────────────────

TOOL_REGISTRY: Dict[str, MCPTool] = {
    "get_customer_data": MCPTool(
        name="get_customer_data",
        description=(
            "Retrieve real-time customer account data from the CRM system. "
            "Use when the user asks about account status, history, or details."
        ),
        parameters={
            "customer_id": MCPToolParameter(
                type="string",
                description="Unique customer identifier (e.g., CUST-12345)",
            ),
            "fields": MCPToolParameter(
                type="array",
                description="Specific fields to return (empty = all fields)",
                required=False,
            ),
        },
    ),
    "search_knowledge_base": MCPTool(
        name="search_knowledge_base",
        description=(
            "Search the internal knowledge base for documentation, FAQs, "
            "and procedural guides. Use for policy and procedure questions."
        ),
        parameters={
            "query": MCPToolParameter(
                type="string",
                description="Natural language search query",
            ),
            "category": MCPToolParameter(
                type="string",
                description="Optional category filter",
                required=False,
                enum=["policy", "procedure", "faq", "technical"],
            ),
        },
    ),
    "get_system_status": MCPTool(
        name="get_system_status",
        description="Check real-time status of internal systems and services.",
        parameters={
            "service_name": MCPToolParameter(
                type="string",
                description="Service to check (e.g., 'payment-gateway', 'auth-service')",
            )
        },
    ),
    "create_ticket": MCPTool(
        name="create_ticket",
        description="Create a support ticket in the ticketing system.",
        parameters={
            "title": MCPToolParameter(type="string", description="Ticket title"),
            "description": MCPToolParameter(type="string", description="Detailed description"),
            "priority": MCPToolParameter(
                type="string",
                description="Ticket priority level",
                enum=["low", "medium", "high", "critical"],
            ),
            "customer_id": MCPToolParameter(
                type="string",
                description="Associated customer ID",
                required=False,
            ),
        },
    ),
}


# ── MCP Endpoints ─────────────────────────────────────────────────────────

@app.get("/mcp/tools", response_model=List[MCPTool])
async def list_tools():
    """
    Tool discovery endpoint — returns all available MCP tools.
    LLM clients call this on initialization to learn what tools are available.
    """
    return list(TOOL_REGISTRY.values())


@app.post("/mcp/tools/call", response_model=MCPToolCallResponse)
async def call_tool(request: MCPToolCallRequest):
    """
    Tool execution endpoint — executes the requested tool with provided params.
    """
    tool = TOOL_REGISTRY.get(request.tool_name)
    if not tool:
        raise HTTPException(
            status_code=404,
            detail=f"Tool '{request.tool_name}' not found. Available: {list(TOOL_REGISTRY.keys())}",
        )

    logger.info(
        f"MCP tool call: tool={request.tool_name} "
        f"session={request.session_id} "
        f"params={list(request.parameters.keys())}"
    )

    try:
        handler = TOOL_HANDLERS.get(request.tool_name)
        if not handler:
            raise ValueError(f"No handler registered for tool: {request.tool_name}")
        result = await handler(request.parameters)
        return MCPToolCallResponse(
            tool_name=request.tool_name,
            result=result,
            success=True,
        )
    except Exception as e:
        logger.error(f"Tool execution failed: {request.tool_name} — {e}")
        return MCPToolCallResponse(
            tool_name=request.tool_name,
            result=None,
            success=False,
            error=str(e),
        )


# ── Tool Handlers (Mock implementations — replace with real integrations) ──

async def handle_get_customer_data(params: dict) -> dict:
    """Mock CRM lookup — replace with actual CRM API call."""
    await asyncio.sleep(0.05)  # simulate network latency
    return {
        "customer_id": params["customer_id"],
        "name": "Jane Doe",
        "account_status": "active",
        "plan": "Enterprise",
        "since": "2021-03-15",
        "open_tickets": 2,
        "last_contact": "2026-03-10",
    }


async def handle_search_knowledge_base(params: dict) -> dict:
    """Mock KB search — replace with actual search/vector DB call."""
    return {
        "query": params["query"],
        "results": [
            {
                "title": "Data Retention Policy v3.2",
                "excerpt": "Customer data must be retained for 7 years...",
                "relevance": 0.94,
                "url": "/docs/policy/data-retention",
            }
        ],
        "total_results": 1,
    }


async def handle_get_system_status(params: dict) -> dict:
    return {
        "service": params["service_name"],
        "status": "operational",
        "uptime_pct": 99.98,
        "last_incident": "2026-02-14T08:32:00Z",
        "response_time_ms": 45,
    }


async def handle_create_ticket(params: dict) -> dict:
    ticket_id = f"TKT-{hash(params['title']) % 100000:05d}"
    return {
        "ticket_id": ticket_id,
        "status": "created",
        "priority": params["priority"],
        "url": f"https://support.internal/tickets/{ticket_id}",
    }


TOOL_HANDLERS = {
    "get_customer_data": handle_get_customer_data,
    "search_knowledge_base": handle_search_knowledge_base,
    "get_system_status": handle_get_system_status,
    "create_ticket": handle_create_ticket,
}
