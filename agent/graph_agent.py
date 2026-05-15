# Agente RPA con LangGraph: nodos, estado, edges.
# Mejora obligatoria + opcionales B (human-in-the-loop) y C (SqliteSaver).

from __future__ import annotations

import json
from typing import Any, Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, StateGraph

from agent.llm import build_llm
from agent.tools import TOOLS
from shared.config import BASE_DIR

# Ruta de la base de datos SQLite para persistencia de sesiones.
SQLITE_DB_PATH = BASE_DIR / "langgraph_sessions.db"

# System prompt.
GRAPH_SYSTEM_PROMPT = "\n".join(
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


# --- Nodos del grafo ---

def agent_node(state: dict) -> dict:
    # Nodo principal: el LLM decide qué tool llamar o responde.
    llm = build_llm()
    llm_with_tools = llm.bind_tools(TOOLS)

    messages = list(state["messages"])
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=GRAPH_SYSTEM_PROMPT)] + messages

    response = llm_with_tools.invoke(messages)
    if response.tool_calls:
        names = [tc["name"] for tc in response.tool_calls]
        print(f"  [GRAPH] agent -> tool calls: {names}")
    else:
        print("  [GRAPH] agent -> respuesta final")

    return {"messages": [response]}


def tool_node(state: dict) -> dict:
    # Nodo que ejecuta las tools invocadas por el LLM.
    messages = state["messages"]
    last = messages[-1]

    results = []
    tools_by_name = {t.name: t for t in TOOLS}

    for tc in last.tool_calls:
        tool_name = tc["name"]
        tool_args = tc["args"]
        print(f"  [GRAPH] tools -> {tool_name}({tool_args})")

        tool_fn = tools_by_name.get(tool_name)
        if tool_fn is None:
            result = f"Tool '{tool_name}' no encontrada."
        else:
            try:
                result = tool_fn.invoke(tool_args)
            except Exception as exc:
                result = {"error": f"Error ejecutando {tool_name}: {exc}"}

        results.append(
            ToolMessage(
                content=json.dumps(result, ensure_ascii=False),
                tool_call_id=tc["id"],
            )
        )

    return {"messages": results}


# --- Human-in-the-loop: confirmación antes de ejecutar run_workflow ---

def confirmation_node(state: dict) -> dict:
    # Muestra parámetros y pide confirmación al usuario antes de ejecutar.
    messages = state["messages"]
    last = messages[-1]

    run_calls = [tc for tc in (last.tool_calls or []) if tc["name"] == "run_workflow"]
    if not run_calls:
        return {"messages": []}

    for rc in run_calls:
        wf_id = rc["args"].get("workflow_id", "?")
        params = rc["args"].get("params", {})
        print("\n" + "=" * 50)
        print("  [CONFIRMACIÓN] El agente quiere ejecutar:")
        print(f"  Workflow: {wf_id}")
        print(f"  Parámetros: {json.dumps(params, ensure_ascii=False, indent=4)}")
        print("=" * 50)

    try:
        respuesta = input("  ¿Confirmar ejecución? (s/n): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        respuesta = "n"

    if respuesta in {"s", "si", "sí", "y", "yes"}:
        print("  [CONFIRMACIÓN] Ejecutando workflow...")
        return {"messages": []}
    else:
        cancelled = []
        for tc in last.tool_calls:
            cancelled.append(
                ToolMessage(
                    content=json.dumps(
                        {"ok": False, "error": "Ejecución cancelada por el usuario."},
                        ensure_ascii=False,
                    ),
                    tool_call_id=tc["id"],
                )
            )
        print("  [CONFIRMACIÓN] Ejecución cancelada.")
        return {"messages": cancelled}


# --- Edges condicionales ---

def should_continue(state: dict) -> Literal["confirm", "tools", "end"]:
    # Decide si ir a confirm, tools o finalizar.
    last = state["messages"][-1]
    if not getattr(last, "tool_calls", None):
        return "end"
    has_run = any(tc["name"] == "run_workflow" for tc in last.tool_calls)
    if has_run:
        return "confirm"
    return "tools"


def after_confirmation(state: dict) -> Literal["tools", "agent"]:
    # Si canceló (hay ToolMessage) -> agent. Si confirmó -> tools.
    messages = state["messages"]
    if messages and isinstance(messages[-1], ToolMessage):
        return "agent"
    return "tools"


# --- Checkpointers ---

def build_sqlite_saver():
    # SqliteSaver para persistir conversaciones en disco.
    import sqlite3
    from langgraph.checkpoint.sqlite import SqliteSaver
    conn = sqlite3.connect(str(SQLITE_DB_PATH), check_same_thread=False)
    return SqliteSaver(conn)


def build_memory_saver():
    # InMemorySaver como fallback.
    from langgraph.checkpoint.memory import InMemorySaver
    return InMemorySaver()


# --- Construcción del grafo ---

def build_graph_agent(checkpointer=None, use_sqlite=True):
    from langgraph.graph import MessagesState

    if checkpointer is None:
        if use_sqlite:
            try:
                checkpointer = build_sqlite_saver()
                print(f"  [GRAPH] Usando SqliteSaver -> {SQLITE_DB_PATH}")
            except Exception as exc:
                print(f"  [GRAPH] SqliteSaver no disponible ({exc}), usando InMemorySaver.")
                checkpointer = build_memory_saver()
        else:
            checkpointer = build_memory_saver()

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_node("confirm", confirmation_node)
    graph.set_entry_point("agent")

    graph.add_conditional_edges(
        "agent",
        should_continue,
        {"confirm": "confirm", "tools": "tools", "end": END},
    )
    graph.add_conditional_edges(
        "confirm",
        after_confirmation,
        {"tools": "tools", "agent": "agent"},
    )
    graph.add_edge("tools", "agent")

    return graph.compile(checkpointer=checkpointer)


def invoke_graph_agent(agent: Any, message: str, thread_id: str = "cli-graph") -> str:
    config = {"configurable": {"thread_id": thread_id}}
    result = agent.invoke(
        {"messages": [HumanMessage(content=message)]},
        config=config,
    )
    return result["messages"][-1].content


def stream_graph_agent(agent: Any, message: str, thread_id: str = "cli-graph") -> str:
    # Stream limpio: solo trazas [GRAPH], sin pretty_print.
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
            if isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
                final = msg.content

    return final
