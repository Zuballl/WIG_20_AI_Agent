import json

from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import EmbeddedResource, ImageContent, TextContent, Tool
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.routing import Mount, Route

from wig20_agent.mcp.repository import (
    get_biggest_recent_movers,
    get_latest_stock_price,
    get_latest_update_time,
    get_price_history,
    get_top_by_market_cap,
    list_symbols,
)

server = Server("wig20-data")
sse = SseServerTransport("/messages/")


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_stock_price",
            description="Get current stock price for a WIG20 company.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_name": {
                        "type": "string",
                        "description": "Company name (e.g., Orlen)",
                    }
                },
                "required": ["company_name"],
            },
        ),
        Tool(
            name="get_price_history",
            description="Get price history for a company.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_name": {
                        "type": "string",
                        "description": "Company name (e.g., Orlen)",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of recent records (default 10)",
                        "minimum": 1,
                        "maximum": 200,
                    },
                },
                "required": ["company_name"],
            },
        ),
        Tool(
            name="get_latest_update_time",
            description="Get the time of the latest data update.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_name": {
                        "type": "string",
                        "description": "Optional company name",
                    }
                },
            },
        ),
        Tool(
            name="get_top_by_market_cap",
            description="Get companies with the highest market capitalization.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of results (default 10)",
                        "minimum": 1,
                        "maximum": 100,
                    }
                },
            },
        ),
        Tool(
            name="get_biggest_recent_movers",
            description="Get companies with biggest percentage change in given time window.",
            inputSchema={
                "type": "object",
                "properties": {
                    "window_minutes": {
                        "type": "integer",
                        "description": "Time window in minutes (default 60)",
                        "minimum": 1,
                        "maximum": 1440,
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of results (default 5)",
                        "minimum": 1,
                        "maximum": 50,
                    },
                },
            },
        ),
        Tool(
            name="list_symbols",
            description="List of available symbols/companies.",
            inputSchema={
                "type": "object",
                "properties": {
                    "search": {
                        "type": "string",
                        "description": "Optional filter by name",
                    }
                },
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict | None
) -> list[TextContent | ImageContent | EmbeddedResource]:
    args = arguments or {}

    try:
        if name == "get_stock_price":
            company_name = args.get("company_name")
            if not company_name:
                return [TextContent(type="text", text="Error: Company name not provided.")]

            result = get_latest_stock_price(company_name)
            if result:
                return [
                    TextContent(
                        type="text",
                        text=f"Found: {result['name']} costs {result['price']} PLN.",
                    )
                ]
            return [
                TextContent(
                    type="text",
                    text=f"Company '{company_name}' not found.",
                )
            ]

        if name == "get_price_history":
            company_name = args.get("company_name")
            if not company_name:
                return [TextContent(type="text", text="Error: Company name not provided.")]

            limit = int(args.get("limit", 10))
            rows = get_price_history(company_name, limit)
            return [TextContent(type="text", text=json.dumps(rows, default=str, ensure_ascii=False))]

        if name == "get_latest_update_time":
            company_name = args.get("company_name")
            row = get_latest_update_time(company_name)
            return [TextContent(type="text", text=json.dumps(row, default=str, ensure_ascii=False))]

        if name == "get_top_by_market_cap":
            limit = int(args.get("limit", 10))
            rows = get_top_by_market_cap(limit)
            return [TextContent(type="text", text=json.dumps(rows, default=str, ensure_ascii=False))]

        if name == "get_biggest_recent_movers":
            window_minutes = int(args.get("window_minutes", 60))
            limit = int(args.get("limit", 5))
            rows = get_biggest_recent_movers(window_minutes, limit)
            return [TextContent(type="text", text=json.dumps(rows, default=str, ensure_ascii=False))]

        if name == "list_symbols":
            rows = list_symbols(args.get("search"))
            return [TextContent(type="text", text=json.dumps(rows, default=str, ensure_ascii=False))]

        raise ValueError(f"Unknown tool: {name}")
    except Exception as exc:
        return [TextContent(type="text", text=f"Tool error: {exc}")]


async def handle_sse(request: Request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as streams:
        await server.run(streams[0], streams[1], server.create_initialization_options())


app = Starlette(
    routes=[
        Route("/sse", endpoint=handle_sse),
        Mount("/messages", app=sse.handle_post_message),
    ]
)
