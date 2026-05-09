import httpx
from pydantic import BaseModel

from wig20_agent.core.config import settings


class OllamaResponse(BaseModel):
    response: str = ""


def _chat_url() -> str:
    if settings.ollama_url.endswith("/api/generate"):
        return settings.ollama_url.replace("/api/generate", "/api/chat")
    return "http://ollama:11434/api/chat"


def _extract_json_object(raw: str) -> dict | None:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:].strip()

    try:
        parsed = httpx.Response(200, content=text).json()
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    candidate = text[start : end + 1]
    try:
        parsed = httpx.Response(200, content=candidate).json()
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        return None
    return None


async def choose_tool_with_ollama(user_text: str, tools: list[dict]) -> dict | None:
    system_prompt = (
        "You are a tool router for stock assistant queries. "
        "Choose the single best tool from the provided list. "
        "Return ONLY JSON object with keys: tool, arguments, confidence, reason. "
        "If no tool should be called, set tool to null and arguments to {}."
    )

    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "format": "json",
        "messages": [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": (
                    f"User query:\n{user_text}\n\n"
                    f"Available tools (JSON):\n{tools}\n\n"
                    "Return JSON only."
                ),
            },
        ],
        "options": {"temperature": 0},
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(_chat_url(), json=payload)
            response.raise_for_status()
    except Exception:
        return None

    body = response.json()
    content = body.get("message", {}).get("content", "")
    parsed = _extract_json_object(content)
    if not parsed:
        return None

    tool_name = parsed.get("tool")
    arguments = parsed.get("arguments")
    confidence = parsed.get("confidence", 0)
    reason = parsed.get("reason", "")

    if tool_name is not None and not isinstance(tool_name, str):
        return None
    if arguments is None:
        arguments = {}
    if not isinstance(arguments, dict):
        arguments = {}

    return {
        "tool": tool_name,
        "arguments": arguments,
        "confidence": confidence,
        "reason": reason,
    }


async def ask_ollama(prompt: str) -> str:
    payload = {
        "model": settings.ollama_model,
        "prompt": prompt,
        "stream": False,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(settings.ollama_url, json=payload)
        response.raise_for_status()

    validated = OllamaResponse.model_validate(response.json())
    return validated.response
