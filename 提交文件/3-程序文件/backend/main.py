"""科小助 FastAPI 服务入口：python -m uvicorn backend.main:app"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend import config
from backend.agents.orchestrator import Orchestrator
from backend.rag.retriever import ensure_index


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_index()
    yield


app = FastAPI(title="科小助", lifespan=lifespan)
orch = Orchestrator()


class ChatRequest(BaseModel):
    messages: list[dict]


class ChatResponse(BaseModel):
    reply: str
    sources: list[dict]
    intent: str


class SettingsUpdate(BaseModel):
    api_key: str | None = None    # None=保持不变；""=清除；非空=写入
    base_url: str | None = None
    model: str | None = None
    test: bool = False            # True=保存后实际调用一次 LLM 验证连通性


def _mask(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 8:
        return key[:2] + "****"
    return key[:4] + "****" + key[-4:]


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "llm_available": orch.llm.available,
        "model": orch.llm.model,
    }


@app.get("/api/settings")
def get_settings() -> dict:
    key = config.llm_api_key()
    return {
        "api_key_set": bool(key),
        "api_key_masked": _mask(key),
        "base_url": config.llm_base_url(),
        "model": config.llm_model(),
        "llm_available": orch.llm.available,
    }


@app.post("/api/settings")
def post_settings(payload: SettingsUpdate) -> dict:
    config.update_settings(
        api_key=payload.api_key,
        base_url=payload.base_url,
        model=payload.model,
    )
    orch.reload_llm()
    result = get_settings()
    if payload.test:
        ok = orch.llm.available and bool(
            orch.llm.chat(
                [{"role": "system", "content": "只回复两个字：OK"}],
                temperature=0.0,
                max_tokens=8,
            )
        )
        result["test_ok"] = ok
    return result


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> dict:
    return orch.chat(req.messages)


app.mount("/", StaticFiles(directory=str(config.FRONTEND_DIR), html=True), name="static")
