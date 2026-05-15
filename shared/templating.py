# Renderizado de placeholders dentro de workflows JSON.

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any


PLACEHOLDER_RE = re.compile(r"{{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*}}")


def render_value(value: Any, params: dict[str, Any]) -> Any:
    if isinstance(value, str):
        def replace(match: re.Match[str]) -> str:
            key = match.group(1)
            if key not in params:
                raise KeyError(f"Falta el parámetro requerido: {key}")
            return str(params[key])

        return PLACEHOLDER_RE.sub(replace, value)

    if isinstance(value, list):
        return [render_value(item, params) for item in value]

    if isinstance(value, dict):
        return {key: render_value(item, params) for key, item in value.items()}

    return value


def render_workflow(workflow: dict[str, Any], params: dict[str, Any]) -> dict[str, Any]:
    return render_value(deepcopy(workflow), params)
