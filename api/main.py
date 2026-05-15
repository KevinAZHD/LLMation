# FastAPI para exponer el agente a la UI MAUI Blazor Hybrid.

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent.agent import build_agent, invoke_agent
from api.schemas import ChatRequest, ChatResponse, ProcedureSummary
from shared.workflow_store import list_workflows


app = FastAPI(title="RPA RAG Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = build_agent()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/procedures", response_model=list[ProcedureSummary])
def procedures() -> list[ProcedureSummary]:
    return [
        ProcedureSummary(
            id=workflow.get("id", ""),
            titulo=workflow.get("titulo", ""),
            descripcion=workflow.get("descripcion"),
        )
        for workflow in list_workflows()
    ]


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        answer = invoke_agent(agent, request.message, thread_id=request.thread_id)
    except Exception as exc:
        answer = f"No pude completar la petición: {exc}"
    return ChatResponse(answer=answer, thread_id=request.thread_id)
