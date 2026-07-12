"""
LLM Router — swap Gemini / Grok for chart-vision insight generation.
One interface: analyze_chart(image_bytes, question, provider) -> dict
"""
import base64
import json
import os
from enum import Enum
import httpx

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv optional; falls back to real env vars if not installed


class Provider(str, Enum):
    GEMINI = "gemini"
    GROK = "grok"


SYSTEM_PROMPT = """You are a BI analyst. You are given a chart image.
Return ONLY valid JSON, no markdown fences, no preamble:
{
  "chart_type": "...",
  "key_insight": "...",
  "trend": "up|down|flat|mixed",
  "anomalies": ["..."],
  "top_values": ["..."],
  "recommendation": "..."
}
"""

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GROK_API_KEY = os.environ.get("GROK_API_KEY")


def _b64(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode("utf-8")


async def _call_gemini(image_bytes: bytes, question: str) -> dict:
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    )
    payload = {
        "contents": [{
            "parts": [
                {"text": f"{SYSTEM_PROMPT}\n\nUser question: {question}"},
                {"inline_data": {"mime_type": "image/png", "data": _b64(image_bytes)}},
            ]
        }],
        "generationConfig": {"temperature": 0.2},
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return _safe_json(text)


async def _call_grok(image_bytes: bytes, question: str) -> dict:
    # Grok vision via xAI API (OpenAI-compatible schema)
    url = "https://api.x.ai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROK_API_KEY}"}
    payload = {
        "model": "grok-4.3",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": question},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{_b64(image_bytes)}"},
                    },
                ],
            },
        ],
        "temperature": 0.2,
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
        data = r.json()
        text = data["choices"][0]["message"]["content"]
        return _safe_json(text)


def _safe_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.split("json", 1)[-1] if text.lower().startswith("json") else text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw_output": text, "parse_error": True}


async def analyze_chart(
    image_bytes: bytes,
    question: str = "Analyze this chart and give business insights.",
    provider: Provider = Provider.GEMINI,
    fallback: bool = True,
) -> dict:
    """
    Main entry point. Tries `provider`, falls back to the other on failure
    if fallback=True.
    """
    order = [provider] + [p for p in Provider if p != provider]
    if not fallback:
        order = [provider]

    last_err = None
    for p in order:
        try:
            if p == Provider.GEMINI:
                result = await _call_gemini(image_bytes, question)
            else:
                result = await _call_grok(image_bytes, question)
            result["_provider_used"] = p.value
            return result
        except Exception as e:  # noqa: BLE001
            last_err = e
            continue
    return {"error": str(last_err), "_provider_used": None}
