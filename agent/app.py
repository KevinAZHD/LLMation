# CLI de chat para hablar con el agente RPA.

from __future__ import annotations

import sys
import warnings

# Silenciar advertencias de deprecación de LangChain/LangGraph.
# Debe ocurrir antes de cualquier import de langgraph/langchain.
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=PendingDeprecationWarning)
try:
    from langchain_core._api.deprecation import (
        LangChainDeprecationWarning,
        LangChainPendingDeprecationWarning,
    )
    warnings.filterwarnings("ignore", category=LangChainDeprecationWarning)
    warnings.filterwarnings("ignore", category=LangChainPendingDeprecationWarning)
except ImportError:
    pass


def _ask_thread_id() -> str:
    # Permite al usuario elegir o crear un thread_id para retomar sesiones.
    print()
    print("  Opciones de sesión:")
    print("  1. Nueva sesión (thread_id automático)")
    print("  2. Retomar sesión anterior (introducir thread_id)")
    print()

    try:
        choice = input("  Elige (1/2): ").strip()
    except (EOFError, KeyboardInterrupt):
        choice = "1"

    if choice == "2":
        try:
            tid = input("  Introduce thread_id: ").strip()
        except (EOFError, KeyboardInterrupt):
            tid = ""
        if tid:
            return tid

    import uuid
    new_id = f"cli-{uuid.uuid4().hex[:8]}"
    print(f"  Thread ID: {new_id}")
    return new_id


def main() -> None:
    use_langgraph = "--langgraph" in sys.argv[1:]

    print("=" * 60)
    if use_langgraph:
        print("  Agente RPA - Chat interactivo (LangGraph)")
        print("  (con confirmación antes de ejecutar + sesiones persistentes)")
        from agent.graph_agent import build_graph_agent, stream_graph_agent

        agent = build_graph_agent()
        stream_fn = stream_graph_agent
        thread_id = _ask_thread_id()
    else:
        print("  Agente RPA - Chat interactivo (create_react_agent)")
        from agent.agent import build_agent, stream_agent

        agent = build_agent()
        stream_fn = stream_agent
        thread_id = "cli-session"

    print(f"  Escribe tu petición en lenguaje natural.")
    print(f"  Comandos: 'salir' | 'exit' | 'quit' para terminar.")
    print("=" * 60)
    print()

    while True:
        try:
            message = input("Tú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo.")
            break

        if not message:
            continue
        if message.lower() in {"salir", "exit", "quit"}:
            print("¡Hasta luego!")
            break

        print()
        answer = stream_fn(agent, message, thread_id=thread_id)
        print(f"\nAgente: {answer}\n")


if __name__ == "__main__":
    main()
