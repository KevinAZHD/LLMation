# Modelos internos del agente.

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ProcedureSearchResult(BaseModel):
    id: str
    titulo: str
    score: float | None = None
    param_schema: dict[str, Any] = Field(default_factory=dict)


class ExtractedParameters(BaseModel):
    nombre: str | None = None
    precio: str | None = None
    stock: str | None = None
    categoria: str | None = None


class WorkflowRunResult(BaseModel):
    ok: bool
    workflow_id: str
    duration_ms: int
    last_text: str | None = None
    error: str | None = None


class AgentTrace(BaseModel):
    event: str
    name: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
