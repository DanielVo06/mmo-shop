import logging

import httpx

from app.config import get_settings

log = logging.getLogger("agents.provider")


async def complete(prompt: str, system: str = "") -> str:
    """Call an OpenAI-compatible provider; return empty string on timeout/quota/network failure."""
    settings = get_settings()
    if not settings.ai_enabled or not settings.ai_api_key:
        return ""
    payload = {
        "model": settings.ai_model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "temperature": 0.2,
    }
    try:
        async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
            response = await client.post(
                f"{settings.ai_base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.ai_api_key}", "Content-Type": "application/json"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        log.warning("AI provider unavailable: %s", type(exc).__name__)
        return ""
