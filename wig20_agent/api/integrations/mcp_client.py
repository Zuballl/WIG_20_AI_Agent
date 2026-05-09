from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from wig20_agent.core.config import settings

def _tool_to_dict(tool: object) -> dict:
    return {
        "name": getattr(tool, "name", ""),
        "description": getattr(tool, "description", ""),
        "input_schema": getattr(tool, "inputSchema", None),
    }


async def list_mcp_tools() -> list[dict]:
    try:
        async with sse_client(settings.mcp_server_url) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                response = await session.list_tools()
                tools = getattr(response, "tools", None) or []
                return [_tool_to_dict(tool) for tool in tools]
    except Exception:
        return []

async def call_mcp_tool(tool_name: str, arguments: dict | None = None) -> str | None:
    try:
        async with sse_client(settings.mcp_server_url) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments=arguments or {})
                if not getattr(result, "content", None):
                    return None
                first = result.content[0]
                return getattr(first, "text", None)
    except Exception:
        return None


async def query_mcp_tool(query_text: str) -> str | None:
    # Compatibility wrapper retained for existing imports.
    del query_text
    return None
