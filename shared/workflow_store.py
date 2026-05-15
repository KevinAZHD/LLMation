# Carga y búsqueda de workflows guardados en disco.

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from shared.config import PROCEDURES_DIR


def workflow_paths(procedures_dir: Path = PROCEDURES_DIR) -> list[Path]:
    return sorted(procedures_dir.glob("*.workflow.json"))


def list_workflows(procedures_dir: Path = PROCEDURES_DIR) -> list[dict[str, Any]]:
    return [load_workflow_from_path(path) for path in workflow_paths(procedures_dir)]


def load_workflow_from_path(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_workflow(workflow_id: str, procedures_dir: Path = PROCEDURES_DIR) -> dict[str, Any]:
    for workflow in list_workflows(procedures_dir):
        if workflow.get("id") == workflow_id:
            return workflow
    raise FileNotFoundError(f"No existe el workflow con id: {workflow_id}")
