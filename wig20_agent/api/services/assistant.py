import json

from wig20_agent.api.integrations.mcp_client import call_mcp_tool, list_mcp_tools
from wig20_agent.api.integrations.ollama_client import ask_ollama, choose_tool_with_ollama


SYSTEM_INSTRUCTION = (
    "You are a WIG20 stock exchange assistant. "
    "You may use MCP (Model Context Protocol) tool outputs provided in system context. "
    "Answer ONLY based on the provided [SYSTEM INFO]. "
    "If information is not available, state it clearly."
)


def _format_prices_table(lines: list[str]) -> str:
    rows: list[tuple[str, str, str]] = []
    for line in lines:
        # Expected format: "Found: SYMBOL costs PRICE PLN."
        payload = line.replace("Found:", "", 1).strip()
        if " costs " not in payload:
            continue

        symbol, price_part = payload.split(" costs ", 1)
        price_value = price_part.removesuffix(" PLN.").strip()
        rows.append((symbol.strip(), price_value, "PLN"))

    if not rows:
        return "No prices available."

    symbol_w = max(len("SYMBOL"), *(len(r[0]) for r in rows))
    price_w = max(len("PRICE"), *(len(r[1]) for r in rows))
    curr_w = len("CCY")

    border = f"+-{'-' * symbol_w}-+-{'-' * price_w}-+-{'-' * curr_w}-+"
    header = f"| {'SYMBOL'.ljust(symbol_w)} | {'PRICE'.rjust(price_w)} | {'CCY'.ljust(curr_w)} |"
    body = [
        f"| {symbol.ljust(symbol_w)} | {price.rjust(price_w)} | {currency.ljust(curr_w)} |"
        for symbol, price, currency in rows
    ]

    return "\n".join(["Latest tracked prices:", border, header, border, *body, border])


def _format_table(title: str, headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return f"{title}\nNo rows returned."

    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    border = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(headers[i].ljust(widths[i]) for i in range(len(headers))) + " |"
    body = [
        "| " + " | ".join(row[i].ljust(widths[i]) for i in range(len(headers))) + " |"
        for row in rows
    ]
    return "\n".join([title, border, header_line, border, *body, border])


def _render_tool_result(tool_name: str, tool_result: str) -> str | None:
    if tool_name == "get_stock_price":
        return tool_result

    try:
        parsed = json.loads(tool_result)
    except Exception:
        return tool_result

    if tool_name == "get_top_by_market_cap" and isinstance(parsed, list):
        rows = [[str(i + 1), row.get("name", ""), str(row.get("market_cap", ""))] for i, row in enumerate(parsed)]
        return _format_table("Top by market cap:", ["#", "SYMBOL", "MARKET_CAP"], rows)

    if tool_name == "get_biggest_recent_movers" and isinstance(parsed, list):
        rows = [
            [
                row.get("name", ""),
                str(row.get("old_price", "")),
                str(row.get("new_price", "")),
                f"{row.get('change_percent', '')}%",
            ]
            for row in parsed
        ]
        return _format_table("Biggest recent movers:", ["SYMBOL", "OLD", "NEW", "CHANGE"], rows)

    if tool_name == "get_price_history" and isinstance(parsed, list):
        rows = [[row.get("name", ""), str(row.get("price", "")), str(row.get("time", ""))] for row in parsed]
        return _format_table("Price history:", ["SYMBOL", "PRICE", "TIME"], rows)

    if tool_name == "list_symbols" and isinstance(parsed, list):
        rows = [[row.get("name", ""), str(row.get("market_cap", ""))] for row in parsed]
        return _format_table("Available symbols:", ["SYMBOL", "MARKET_CAP"], rows)

    if tool_name == "get_latest_update_time" and isinstance(parsed, dict):
        return f"Latest update time: {parsed.get('latest_update', 'no data available')}"

    return tool_result


async def answer_user_query(user_text: str) -> tuple[str, str]:
    tools = await list_mcp_tools()

    lowered = user_text.lower()
    if any(phrase in lowered for phrase in ("what tools", "which tools", "available tools", "list tools")):
        if not tools:
            context = "[SYSTEM INFO]: MCP tool list unavailable."
            return "I cannot retrieve MCP tools right now.", context
        lines = ["Available MCP tools:"]
        for tool in tools:
            name = tool.get("name", "")
            desc = tool.get("description", "")
            lines.append(f"- {name}: {desc}")
        response = "\n".join(lines)
        return response, f"[SYSTEM INFO FROM MCP]: {response}"

    tool_decision = await choose_tool_with_ollama(user_text, tools)
    mcp_result: str | None = None
    selected_tool = None
    selected_args: dict = {}

    if tool_decision and tool_decision.get("tool"):
        selected_tool = str(tool_decision.get("tool"))
        selected_args = tool_decision.get("arguments") or {}

        if (
            isinstance(selected_args, dict)
            and "company_name" in selected_args
            and isinstance(selected_args.get("company_name"), str)
        ):
            company = selected_args["company_name"]
            compact = "".join(ch for ch in company.upper() if ch.isalnum())
            if compact:
                selected_args["company_name"] = compact

        tool_names = {tool.get("name") for tool in tools}
        if selected_tool in tool_names:
            mcp_result = await call_mcp_tool(selected_tool, selected_args)
            if mcp_result:
                rendered = _render_tool_result(selected_tool, mcp_result)
                if rendered:
                    context = (
                        "[SYSTEM INFO FROM MCP]\n"
                        f"Selected tool: {selected_tool}\n"
                        f"Arguments: {selected_args}\n"
                        f"Tool result:\n{mcp_result}"
                    )
                    return rendered, context

    if mcp_result:
        context = (
            "[SYSTEM INFO FROM MCP]\n"
            f"Selected tool: {selected_tool}\n"
            f"Arguments: {selected_args}\n"
            f"Tool result:\n{mcp_result}"
        )
    else:
        reason = tool_decision.get("reason") if tool_decision else "no decision"
        context = f"[SYSTEM INFO]: No MCP tool result available (reason: {reason})."

    full_prompt = (
        f"{SYSTEM_INSTRUCTION}\n\n"
        f"CONTEXT:\n{context}\n\n"
        f"USER QUESTION:\n{user_text}"
    )

    try:
        ai_reply = await ask_ollama(full_prompt)
    except Exception as exc:
        ai_reply = f"Error communicating with AI model: {exc}"

    return ai_reply, context
