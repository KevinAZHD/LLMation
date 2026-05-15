# Construcción del agente principal con create_react_agent (LangGraph prebuilt).

from __future__ import annotations

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent

from agent.llm import build_llm
from agent.tools import TOOLS


# System prompt.

SYSTEM_PROMPT = "\n".join(
    [
        "Eres un agente RPA que ejecuta procedimientos automatizados. Responde en español.",
        "",
        "IMPORTANTE: SIEMPRE usa las tools disponibles. NUNCA describas lo que harías, HAZLO.",
        "",
        "Flujo obligatorio cuando el usuario pide ejecutar una acción:",
        "PASO 1: Llama a search_procedures con la consulta del usuario.",
        "PASO 2: Llama a extract_parameters con user_request y param_schema.",
        "PASO 3: Solo si extract_parameters devuelve null en parámetros requeridos, pregunta al usuario.",
        "PASO 4: Si todo está completo, llama a run_workflow.",
        "PASO 5: Informa al usuario del resultado de forma breve.",
        "",
        "Reglas críticas:",
        "- DEBES llamar a las tools, no solo hablar sobre ellas.",
        "- Después de search_procedures NO preguntes al usuario; tu siguiente acción debe ser extract_parameters.",
        "- No decidas tú si faltan datos mirando el texto: usa extract_parameters primero.",
        "- Si el usuario da todos los datos, ejecuta search, extract y run.",
        "- Si la petición es ambigua, usa list_procedures.",
        "- Recuerda el contexto de la conversación.",
        "- Si una tool falla, informa del error al usuario.",
        "- En la respuesta final no menciones pasos internos ni pegues JSON.",
        "- Responde con un resumen corto: resultado, producto y error si existe.",
    ]
)


# Construcción del agente.

def build_agent(checkpointer=None):
    if checkpointer is None:
        checkpointer = InMemorySaver()

    return create_react_agent(
        model=build_llm(),
        tools=TOOLS,
        prompt=SystemMessage(content=SYSTEM_PROMPT),
        checkpointer=checkpointer,
    )


def invoke_agent(agent: Any, message: str, thread_id: str = "cli-session") -> str:
    config = {"configurable": {"thread_id": thread_id}}
    result = agent.invoke(
        {"messages": [HumanMessage(content=message)]},
        config=config,
    )
    return result["messages"][-1].content


def _print_event(msg):
    # Imprime solo trazas limpias: tool calls y respuesta final.
    if isinstance(msg, AIMessage):
        if msg.tool_calls:
            for tc in msg.tool_calls:
                print(f"  [TOOL CALL] {tc['name']}({tc['args']})")
        elif msg.content:
            pass  # Se imprime desde app.py como "Agente: ..."
    elif isinstance(msg, ToolMessage):
        # Solo mostrar nombre de tool, sin volcar todo el JSON.
        name = getattr(msg, "name", "tool")
        print(f"  [TOOL RESULT] {name} -> OK")


def stream_agent(agent: Any, message: str, thread_id: str = "cli-session") -> str:
    config = {"configurable": {"thread_id": thread_id}}
    final = ""
    seen = set()

    for event in agent.stream(
        {"messages": [HumanMessage(content=message)]},
        config=config,
        stream_mode="values",
    ):
        for msg in event["messages"]:
            msg_id = id(msg)
            if msg_id in seen:
                continue
            seen.add(msg_id)
            _print_event(msg)
            if isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
                final = msg.content

    return final
