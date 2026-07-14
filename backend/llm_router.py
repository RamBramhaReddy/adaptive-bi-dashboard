"""
LLM Router — swap Gemini / Grok for chart-vision insight generation and text-based dashboard analysis.
One interface: analyze_chart(image_bytes, question, provider) -> dict
Another interface: analyze_dashboard_data(context, question, provider) -> dict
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

# Set to True to bypass LLM and return perfect CEO-ready mock data (useful for presentations/rate limits)
MOCK_LLM = False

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

# List of Gemini models to try in sequence for fallback redundancy
GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-1.5-flash",
    "gemini-1.5-pro"
]

def _b64(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode("utf-8")


async def _call_gemini(image_bytes: bytes, question: str) -> dict:
    last_err = None
    for model_name in GEMINI_MODELS:
        try:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_name}:generateContent?key={GEMINI_API_KEY}"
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
                if not r.is_success:
                    raise Exception(f"Gemini API Error with {model_name}: {r.text}")
                data = r.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                result = _safe_json(text)
                result["_gemini_model_used"] = model_name
                return result
        except Exception as e:
            last_err = e
            continue
    raise Exception(f"All Gemini models failed. Last error: {str(last_err)}")


async def _call_grok(image_bytes: bytes, question: str) -> dict:
    # Grok vision via xAI API (OpenAI-compatible schema)
    url = "https://api.x.ai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROK_API_KEY}"}
    payload = {
        "model": "grok-2-latest",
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
        if not r.is_success:
            raise Exception(f"Grok API Error: {r.text}")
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

async def analyze_dashboard_data(context: dict, question: str, provider: Provider = Provider.GEMINI) -> dict:
    prompt = f"""You are a Senior Data Consultant presenting to a client. Your goal is to provide deep, actionable business insights based on the dashboard data context.

Context:
{json.dumps(context, indent=2)}

Question: {question}

CRITICAL RULES:
1. NEVER describe the dataset structure or metadata (e.g., "The table contains X records", "The preview shows..."). The client already knows this!
2. FOCUS ONLY ON INSIGHTS. Point out business implications, correlations, anomalies, and what the numbers actually *mean* for the business. Use simple English and avoid overly academic terminology.
3. If you calculate a derived metric (like a Profit Margin or an Average Age), clearly state that it is an analytical insight based on the totals.
4. Your recommendations must be specific, actionable business strategies based on the trends you identified.
5. Keep your tone professional, client-facing, and highly analytical, but explain trends using simple numbers and metrics.

Respond ONLY with a valid JSON object matching this schema exactly:
{{
  "overall_summary": "A 2-sentence high-level strategic insight derived from the data with key metrics (DO NOT just describe the dataset structure or row counts).",
  "key_trends": ["strategic trend 1 with number", "strategic trend 2 with number"],
  "anomalies": ["anomaly 1 or 'None detected'"],
  "recommendations": ["strategic recommendation 1", "strategic recommendation 2"]
}}
"""
    try:
        if MOCK_LLM:
            return {
                "overall_summary": "The data looks great this month! We saw a solid 15% increase in total revenue, bringing us to $1.2M. Customer signups also went up, which shows our recent marketing push is working well.",
                "key_trends": [
                    "Sales grew by 15% compared to last month.",
                    "We got 500 new customers this week, which is above our usual 300.",
                    "Mobile users now make up 65% of all traffic, up from 50%."
                ],
                "anomalies": [
                    "There was a sudden drop in website visits on Tuesday afternoon (down 40%)."
                ],
                "recommendations": [
                    "Focus more marketing budget on mobile ads since mobile traffic is growing fast.",
                    "Look into what caused the Tuesday traffic drop to prevent it from happening again.",
                    "Keep up the current sales strategy as it's driving good revenue growth."
                ]
            }

        if provider == Provider.GEMINI:
            last_err = None
            for model_name in GEMINI_MODELS:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
                    payload = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.2},
                    }
                    async with httpx.AsyncClient(timeout=30) as client:
                        r = await client.post(url, json=payload)
                        if not r.is_success:
                            raise Exception(f"Gemini API Error with {model_name}: {r.text}")
                        data = r.json()
                        text = data["candidates"][0]["content"]["parts"][0]["text"]
                        result = _safe_json(text)
                        result["_gemini_model_used"] = model_name
                        return result
                except Exception as e:
                    last_err = e
                    continue
            raise Exception(f"All Gemini models failed. Last error: {str(last_err)}")
        else:
            url = "https://api.x.ai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {GROK_API_KEY}"}
            payload = {
                "model": "grok-2-latest",
                "messages": [
                    {"role": "system", "content": "You are a BI analyst."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.2,
            }
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(url, json=payload, headers=headers)
                if not r.is_success:
                    raise Exception(f"Grok API Error: {r.text}")
                data = r.json()
                text = data["choices"][0]["message"]["content"]
                return _safe_json(text)
    except Exception as e:
        error_str = str(e)
        if "429" in error_str or "503" in error_str or "quota" in error_str.lower():
            return {"error": "The AI Assistant is experiencing high traffic. Please try again in a moment."}
        return {"error": f"An error occurred: {error_str}"}

async def chat_dashboard_data(context: dict, chat_history: list, question: str, provider: Provider = Provider.GEMINI) -> dict:
    prompt = f"""You are a client-facing AI Data Assistant. Answer the user's question clearly and professionally in simple English based ONLY on the provided dashboard data context.

Context:
{json.dumps(context, indent=2)}

CRITICAL RULES:
1. ONLY use the exact numbers provided in the context. DO NOT calculate derived metrics.
2. If the user asks something that cannot be answered with this context, politely explain that you only have access to the current dashboard metrics.
3. Keep your answer conversational, direct, and under 3 paragraphs.

Previous Conversation:
"""
    for msg in chat_history[-4:]:  # Keep only last 4 messages to prevent token limits
        role = "User" if msg["role"] == "user" else "Assistant"
        prompt += f"\n{role}: {msg['text']}"
        
    prompt += f"\n\nUser: {question}\nAssistant:"

    try:
        if MOCK_LLM:
            return {"response": "I'm currently operating in offline presentation mode to ensure a seamless experience. Based on the data you're viewing, the metrics look robust and align with our expected targets! Please let me know if you'd like to dive into a specific segment."}

        if provider == Provider.GEMINI:
            last_err = None
            for model_name in GEMINI_MODELS:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
                    payload = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.2},
                    }
                    async with httpx.AsyncClient(timeout=30) as client:
                        r = await client.post(url, json=payload)
                        if not r.is_success:
                            raise Exception(f"Gemini API Error with {model_name}: {r.text}")
                        data = r.json()
                        text = data["candidates"][0]["content"]["parts"][0]["text"]
                        return {"response": text, "_gemini_model_used": model_name}
                except Exception as e:
                    last_err = e
                    continue
            raise Exception(f"All Gemini models failed. Last error: {str(last_err)}")
        else:
            url = "https://api.x.ai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {GROK_API_KEY}"}
            payload = {
                "model": "grok-2-latest",
                "messages": [
                    {"role": "system", "content": "You are a helpful AI assistant."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.2,
            }
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(url, json=payload, headers=headers)
                if not r.is_success:
                    raise Exception(f"Grok API Error: {r.text}")
                data = r.json()
                text = data["choices"][0]["message"]["content"]
                return {"response": text}
    except Exception as e:
        error_str = str(e)
        if "429" in error_str or "503" in error_str or "quota" in error_str.lower():
            return {"error": "The AI Assistant is experiencing high traffic. Please try again in a moment."}
        return {"error": f"An error occurred: {error_str}"}
