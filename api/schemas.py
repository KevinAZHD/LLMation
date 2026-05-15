# DTOs HTTP de FastAPI.

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str
    thread_id: str = "ui-session"


class ChatResponse(BaseModel):
    answer: str
    thread_id: str
    traces: list[dict[str, Any]] = Field(default_factory=list)


class ProcedureSummary(BaseModel):
    id: str
    titulo: str
    descripcion: str | None = None
