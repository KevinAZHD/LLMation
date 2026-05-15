# Tools visibles para el agente.

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

from langchain_chroma import Chroma
from langchain_core.tools import tool

from agent.llm import build_llm
from agent.runner import run_workflow_by_id
from rag.index_procedures import COLLECTION_NAME, get_embeddings
from shared.config import CHROMA_DIR
from shared.workflow_store import list_workflows, load_workflow


LIST_PROCEDURES_DESCRIPTION = (
    "Lista todos los procedimientos RPA disponibles. Úsala cuando la petición "
    "sea ambigua o el usuario pregunte qué procedimientos existen. Devuelve id, "
    "título, descripción y param_schema."
)

SEARCH_PROCEDURES_DESCRIPTION = (
    "Busca procedimientos RPA relevantes en ChromaDB para una consulta en "
    "lenguaje natural. Úsala antes de ejecutar acciones como dar de alta, crear "
    "o registrar. Devuelve id, título, score y param_schema."
)

EXTRACT_PARAMETERS_DESCRIPTION = (
    "Extrae parámetros estructurados desde la petición original del usuario y "
    "el param_schema del procedimiento elegido. Devuelve un objeto JSON con los "
    "parámetros listos para run_workflow, usando null si falta alguno."
)

RUN_WORKFLOW_DESCRIPTION = (
    "Ejecuta un workflow RPA por id con parámetros ya extraídos. Renderiza "
    "placeholders y usa Playwright para ejecutar wait, click, type, select y "
    "wait_for_text. Solo debe usarse si los parámetros requeridos están presentes."
)


# Utilidades internas.

def _strip_json_fences(text: str) -> str:
    # Limpia fences de Markdown que el LLM pueda añadir.
    text = text.strip()
    text = re.sub(r"^```(?:json)?[\s]*", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"```\s*$", "", text).strip()
    return text


def _get_vectorstore() -> Chroma:
    return Chroma(
        persist_directory=str(CHROMA_DIR),
        embedding_function=get_embeddings(),
        collection_name=COLLECTION_NAME,
    )


def _normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _workflow_text(workflow: dict[str, Any]) -> str:
    return _normalize_text(
        " ".join(
            [
                str(workflow.get("id", "")),
                str(workflow.get("titulo", "")),
                str(workflow.get("descripcion", "")),
                " ".join(str(tag) for tag in workflow.get("tags", [])),
            ]
        )
    )


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def _intent_bonus(query: str, workflow: dict[str, Any]) -> float:
    query_text = _normalize_text(query)
    workflow_text = _workflow_text(workflow)

    wants_baja = _contains_any(
        query_text,
        ("dar de baja", "baja", "eliminar", "elimina", "borrar", "borra", "retirar", "retira"),
    )
    wants_alta = _contains_any(
        query_text,
        ("dar de alta", "alta", "crear", "crea", "registrar", "registra", "nuevo", "nueva", "agregar", "agrega"),
    )
    wants_stock_update = _contains_any(
        query_text,
        ("actualizar", "actualiza", "modificar", "modifica", "cambiar", "cambia", "ajustar", "ajusta"),
    ) or ("stock" in query_text and not wants_alta and not wants_baja)

    is_baja = _contains_any(workflow_text, ("baja", "eliminar", "borrar", "delete"))
    is_alta = "alta" in workflow_text
    is_stock_update = "stock" in workflow_text and _contains_any(
        workflow_text,
        ("actualizacion", "actualizar", "modificar", "update"),
    )

    bonus = 0.0
    if wants_alta and is_alta:
        bonus += 1.0
    if wants_stock_update and is_stock_update:
        bonus += 1.0
    if wants_baja and is_baja:
        bonus += 1.0
    return bonus


def _missing_required_params(workflow_id: str, params: dict[str, Any]) -> list[str]:
    workflow = load_workflow(workflow_id)
    schema = workflow.get("param_schema", {})
    return [
        name
        for name, spec in schema.items()
        if spec.get("required") and params.get(name) in (None, "")
    ]


def _first_match(text: str, patterns: tuple[str, ...]) -> str | None:
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip(" ,.;:")
    return None


def _infer_parameters_from_text(
    user_request: str,
    param_schema: dict[str, Any],
) -> dict[str, Any]:
    inferred: dict[str, Any] = {}
    text = user_request.strip()
    text_norm = _normalize_text(text)

    if "categoria" in param_schema:
        values = param_schema.get("categoria", {}).get("values", [])
        for value in values:
            if _normalize_text(str(value)) in text_norm:
                inferred["categoria"] = value
                break

    if "precio" in param_schema:
        precio = _first_match(
            text,
            (
                r"(?:precio|vale|cuesta)\s*(?:de|es|=|:)?\s*([0-9]+(?:[.,][0-9]+)?)",
                r"([0-9]+(?:[.,][0-9]+)?)\s*(?:€|euros?)",
            ),
        )
        if precio is not None:
            inferred["precio"] = precio.replace(",", ".")

    if "stock" in param_schema:
        stock = _first_match(
            text,
            (
                r"(?:stock|existencias?)\D{0,80}?([0-9]+)",
                r"\ba\s+([0-9]+)\s*(?:unidades|uds?)",
                r"([0-9]+)\s*(?:unidades|uds?)",
            ),
        )
        if stock is not None:
            inferred["stock"] = stock

    if "nombre" in param_schema:
        nombre = _first_match(
            text,
            (
                r"producto\s*:?\s*(.+?)(?:,\s*precio|\s+precio|,\s*stock|\s+stock|,\s*categoria|\s+categoria|\s+a\s+[0-9]+\s*(?:unidades|uds?)|$)",
                r"(?:stock|baja|eliminar|elimina|borrar|borra)(?:\s+(?:de|del|el|la|producto))*\s+(.+?)(?:,\s*precio|\s+precio|,\s*categoria|\s+categoria|\s+a\s+[0-9]+\s*(?:unidades|uds?)|$)",
                r"(?:de\s+alta|crear|crea|registrar|registra|agregar|agrega)(?:\s+(?:un|una|el)?\s*producto)?\s*:?\s*(.+?)(?:,\s*precio|\s+precio|,\s*stock|\s+stock|,\s*categoria|\s+categoria|$)",
            ),
        )
        if nombre is not None:
            inferred["nombre"] = nombre

    return inferred


def _merge_inferred_parameters(
    extracted: dict[str, Any],
    inferred: dict[str, Any],
) -> dict[str, Any]:
    merged = dict(extracted)
    for key, value in inferred.items():
        if merged.get(key) in (None, "") and value not in (None, ""):
            merged[key] = value
    return merged


# Tools del agente.

@tool(description=LIST_PROCEDURES_DESCRIPTION)
def list_procedures() -> list[dict[str, Any]]:
    return [
        {
            "id": wf.get("id"),
            "titulo": wf.get("titulo"),
            "descripcion": wf.get("descripcion"),
            "param_schema": wf.get("param_schema", {}),
        }
        for wf in list_workflows()
    ]


@tool(description=SEARCH_PROCEDURES_DESCRIPTION)
def search_procedures(query: str, k: int = 3) -> list[dict[str, Any]]:
    vectorstore = _get_vectorstore()
    results = vectorstore.similarity_search_with_score(query, k=k)
    workflows_by_id = {wf.get("id"): wf for wf in list_workflows()}

    ranked = []
    for doc, score in results:
        workflow = workflows_by_id.get(doc.metadata.get("id"), {})
        ranking_score = float(score) - _intent_bonus(query, workflow)
        ranked.append(
            {
                "id": doc.metadata.get("id"),
                "titulo": doc.metadata.get("titulo"),
                "score": round(ranking_score, 4),
                "semantic_score": round(float(score), 4),
                "param_schema": workflow.get("param_schema", {}),
            }
        )

    return [
        item
        for item in sorted(ranked, key=lambda result: result["score"])
    ]


@tool(description=EXTRACT_PARAMETERS_DESCRIPTION)
def extract_parameters(user_request: str, param_schema: dict[str, Any]) -> dict[str, Any]:
    llm = build_llm()
    prompt = (
        "Eres un extractor de parámetros. A partir de la petición del usuario "
        "y el schema de parámetros proporcionado, extrae los valores y devuelve "
        "ÚNICAMENTE un objeto JSON válido, sin explicaciones, sin texto adicional.\n\n"
        "Si un parámetro no está presente en la petición, usa null.\n\n"
        f"Schema de parámetros:\n{json.dumps(param_schema, ensure_ascii=False, indent=2)}\n\n"
        f"Petición del usuario:\n{user_request}"
    )
    response = llm.invoke(prompt)
    content = getattr(response, "content", str(response))
    cleaned = _strip_json_fences(content)

    try:
        extracted = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        inferred = _infer_parameters_from_text(user_request, param_schema)
        if inferred:
            return inferred
        return {"error": f"No se pudo parsear la respuesta del LLM: {exc}", "raw": cleaned}

    inferred = _infer_parameters_from_text(user_request, param_schema)
    return _merge_inferred_parameters(extracted, inferred)


@tool(description=RUN_WORKFLOW_DESCRIPTION)
def run_workflow(workflow_id: str, params: dict[str, Any]) -> dict[str, Any]:
    missing = _missing_required_params(workflow_id, params)
    if missing:
        return {
            "ok": False,
            "workflow_id": workflow_id,
            "duration_ms": 0,
            "last_text": None,
            "error": f"Faltan parámetros requeridos: {', '.join(missing)}",
        }

    return run_workflow_by_id(workflow_id, params)


TOOLS = [search_procedures, list_procedures, extract_parameters, run_workflow]
