"""
FastAPI backend — upload/screenshot a chart, get AI vision insight.
Run: uvicorn main:app --reload --port 8000
"""
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from llm_router import analyze_chart, Provider

app = FastAPI(title="Chart Vision Insight API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    question: str = Form("Analyze this chart and give business insights."),
    provider: str = Form("gemini"),  # "gemini" | "grok"
):
    image_bytes = await file.read()
    prov = Provider.GEMINI if provider == "gemini" else Provider.GROK
    result = await analyze_chart(image_bytes, question=question, provider=prov)
    return result


@app.get("/health")
async def health():
    return {"status": "ok"}
