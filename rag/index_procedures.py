# Indexa workflows de procedures/ en ChromaDB.

from __future__ import annotations

import json
import shutil
from typing import Any

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from shared.config import CHROMA_DIR
from shared.workflow_store import list_workflows


EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "procedures"


def workflow_to_document(workflow: dict[str, Any]) -> Document:
    text = "\n".join(
        [
            f"ID: {workflow.get('id')}",
            f"Título: {workflow.get('titulo')}",
            f"Descripción: {workflow.get('descripcion')}",
            f"Tags: {', '.join(workflow.get('tags', []))}",
            f"Parámetros: {json.dumps(workflow.get('param_schema', {}), ensure_ascii=False)}",
            f"Steps soportados: {', '.join(step.get('type', '') for step in workflow.get('steps', []))}",
        ]
    )
    return Document(
        page_content=text,
        metadata={
            "id": workflow.get("id", ""),
            "titulo": workflow.get("titulo", ""),
        },
    )


def get_embeddings() -> HuggingFaceEmbeddings:
    try:
        return HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"local_files_only": True},
        )
    except Exception:
        return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def index_procedures(clear_existing: bool = True) -> int:
    workflows = list_workflows()
    documents = [workflow_to_document(wf) for wf in workflows]

    if not documents:
        print("[RAG] No hay workflows en procedures/ para indexar.")
        return 0

    if clear_existing and CHROMA_DIR.exists():
        shutil.rmtree(CHROMA_DIR, ignore_errors=True)
        print(f"[RAG] Colección anterior eliminada: {CHROMA_DIR}")

    embeddings = get_embeddings()

    Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        persist_directory=str(CHROMA_DIR),
        collection_name=COLLECTION_NAME,
    )

    print(f"[RAG] Indexados {len(documents)} workflows en {CHROMA_DIR}")
    for doc in documents:
        print(f"  - {doc.metadata.get('id')}: {doc.metadata.get('titulo')}")

    return len(documents)


if __name__ == "__main__":
    index_procedures()
