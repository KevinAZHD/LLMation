# LLMation

Agente autónomo RPA en español que ejecuta procedimientos grabados sobre formularios web locales. Utiliza **RAG** (ChromaDB) para buscar procedimientos, **LangChain/LangGraph** para el agente con tool calling, **Playwright** para la automatización RPA, **FastAPI** como backend HTTP y **LLMation** (MAUI Blazor Hybrid) como interfaz gráfica de usuario.

---

## Índice

1. [Arquitectura](#arquitectura)
2. [Tecnologías y dependencias](#tecnologías-y-dependencias)
3. [Estructura del proyecto](#estructura-del-proyecto)
4. [Requisitos previos](#requisitos-previos)
5. [Instalación y configuración](#instalación-y-configuración)
6. [Arranque rápido](#arranque-rápido)
7. [Uso de la aplicación](#uso-de-la-aplicación)
8. [Recorder de workflows](#recorder-de-workflows)
9. [Decisiones técnicas: LangChain vs LangGraph](#decisiones-técnicas-langchain-vs-langgraph)
10. [Mejora obligatoria: LangGraph](#mejora-obligatoria-langgraph)
11. [Mejoras opcionales implementadas](#mejoras-opcionales-implementadas)

---

## Arquitectura

```
┌──────────────────────────────────────────────────────────────────────┐
│                         Usuario                                     │
│             CLI (agent/app.py)  ó  LLMation (UI MAUI)              │
└──────────────┬───────────────────────────────┬───────────────────────┘
               │ mensaje                       │ HTTP POST /chat
               ▼                               ▼
┌──────────────────────┐         ┌──────────────────────────┐
│   Agente LangChain   │         │     FastAPI (api/)       │
│  create_react_agent  │◄────────┤  /health /chat           │
│                      │         │  /procedures             │
│   Middleware logging  │         └──────────────────────────┘
│   InMemorySaver      │
└──────┬───────────────┘
       │ tool calls (decididas por el LLM)
       ▼
┌──────────────────────────────────────────────────────────────────────┐
│                         4 Tools del Agente                          │
│                                                                      │
│  search_procedures ──► ChromaDB (RAG) ──► resultados + param_schema │
│  list_procedures   ──► procedures/*.workflow.json                   │
│  extract_parameters──► LLM (prompt) ──► JSON con parámetros        │
│  run_workflow      ──► Playwright (RPA) ──► formulario web          │
└──────────────────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────┐
│  Formulario web      │
│  (web_form/)         │
│  + Recorder JS       │
└──────────────────────┘
```

El agente decide **autónomamente** qué tools invocar y en qué orden. `app.py` NO contiene lógica de orquestación: solo instancia el agente y le pasa el mensaje del usuario.

---

## Tecnologías y dependencias

| Componente | Tecnología |
|---|---|
| Agente | LangChain `create_react_agent` + LangGraph |
| LLM local | LM Studio (API compatible OpenAI) |
| RAG / Embeddings | ChromaDB + HuggingFace (`all-MiniLM-L6-v2`) |
| RPA | Playwright (Chromium) |
| Backend HTTP | FastAPI + Uvicorn |
| UI | LLMation (.NET MAUI Blazor Hybrid) |
| Persistencia sesiones | SQLite (via `langgraph-checkpoint-sqlite`) |
| Lenguajes | Python 3.11+ / C# (.NET 10) |

Paquetes Python principales:

- `langchain`, `langgraph` — Agente, tools, middleware
- `langchain-openai` — Conexión al LLM vía API OpenAI
- `langchain-chroma`, `langchain-huggingface` — RAG
- `langgraph-checkpoint-sqlite` — Persistencia de sesiones en SQLite
- `playwright` — Automatización del navegador
- `fastapi`, `uvicorn` — API HTTP
- `python-dotenv` — Variables de entorno

---

## Estructura del proyecto

```
LLMation/
├── .env                        # Variables de entorno (LM Studio, URLs, rutas)
├── requirements.txt            # Dependencias Python
├── Run.bat                     # Script de arranque todo-en-uno (Windows)
├── procedures/                 # Workflows grabados (.workflow.json)
│   ├── alta_producto_v1.workflow.json
│   ├── actualizacion_stock_v1.workflow.json
│   └── baja_producto_v1.workflow.json
├── agent/                      # Lógica del agente
│   ├── llm.py                  # Configuración del LLM (OpenAI-compatible)
│   ├── tools.py                # 4 tools: search, list, extract, run
│   ├── agent.py                # create_react_agent + middleware logging
│   ├── graph_agent.py          # LangGraph: StateGraph + confirmación + SQLite
│   ├── runner.py               # Runner RPA con Playwright
│   ├── schemas.py              # Modelos Pydantic internos
│   └── app.py                  # CLI de chat (sin orquestación)
├── rag/                        # Indexación y búsqueda semántica
│   ├── index_procedures.py     # Indexador en ChromaDB
│   └── chroma_db/              # Datos persistidos (autogenerado)
├── shared/                     # Utilidades compartidas
│   ├── config.py               # Carga de .env y constantes
│   ├── templating.py           # Renderizado de placeholders
│   └── workflow_store.py       # Lectura de workflows desde disco
├── api/                        # Backend HTTP
│   ├── main.py                 # FastAPI: /health, /chat, /procedures
│   └── schemas.py              # DTOs HTTP (ChatRequest, ChatResponse)
├── web_form/                   # Formulario web con recorder
│   ├── index.html              # Formulario + recorder JS integrado
│   └── server.py               # Servidor HTTP local (puerto 8080)
└── ui/                         # Interfaz gráfica
    └── ProductAgentApp/        # LLMation — Proyecto MAUI Blazor Hybrid
        ├── Models/             # DTOs C# (ChatMessage, ChatRequest, etc.)
        ├── Services/           # AgentApiClient (HTTP contra FastAPI)
        ├── ViewModels/         # ChatViewModel (MVVM)
        ├── Components/Pages/   # Home.razor (chat UI)
        └── wwwroot/            # HTML, CSS
```

---

## Requisitos previos

1. **Python 3.11+** instalado y en el PATH.
2. **LM Studio** instalado con un modelo que soporte **function calling**:
   - Recomendados: `Qwen2.5-7B-Instruct`, `Llama-3.1-8B-Instruct`, `Mistral-Small`
   - El servidor local debe estar activo en `http://localhost:1234`.
3. **.NET SDK 10** con la carga de trabajo MAUI instalada (para la UI).
4. **Navegador Chromium** (Playwright lo instala automáticamente).

---

## Instalación y configuración

### 1. Crear entorno virtual e instalar dependencias

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

### 2. Configurar variables de entorno

Editar `.env` en la raíz del proyecto:

```ini
OPENAI_BASE_URL=http://localhost:1234/v1
OPENAI_API_KEY=lm-studio
OPENAI_MODEL=qwen2.5-3b-instruct
FORM_URL=http://localhost:8080/index.html
CHROMA_DIR=rag/chroma_db
PROCEDURES_DIR=procedures
RPA_HEADLESS=false
```

### 3. Configurar LM Studio

1. Abrir LM Studio.
2. Cargar un modelo compatible con function calling.
3. Iniciar el servidor local en `http://localhost:1234`.
4. Verificar que el modelo aparece en la API.

### 4. Indexar procedimientos en ChromaDB

```powershell
python -m rag.index_procedures
```

Esto lee los 3 archivos `.workflow.json` de `procedures/` y los indexa en ChromaDB para búsqueda semántica.

---

## Arranque rápido

### Opción A: Run.bat (todo en uno, recomendado)

El script `Run.bat` arranca automáticamente todos los servicios y presenta un menú interactivo:

```
Ejecutar: Run.bat
```

El menú ofrece 4 opciones:

| Opción | Descripción |
|--------|-------------|
| 1 | **Interfaz Gráfica** — Lanza la UI MAUI LLMation |
| 2 | **Consola (create_react_agent)** — Chat CLI con agente base |
| 3 | **Consola (LangGraph)** — Chat CLI con confirmación + SQLite |
| 4 | **Salir** |

Antes de mostrar el menú, `Run.bat` automáticamente:
- Verifica que Python y .NET estén instalados.
- Activa el entorno virtual.
- Comprueba las dependencias (langchain, langgraph, chromadb, playwright, fastapi).
- Levanta el formulario web (`web_form.server` en puerto 8080).
- Levanta FastAPI (`api.main` en puerto 8000).
- Indexa los procedimientos en ChromaDB.

### Opción B: Arranque manual (3 terminales)

Abrir **3 terminales** en la raíz del proyecto (con el venv activado):

```powershell
# Terminal 1: Servidor del formulario web
python -m web_form.server

# Terminal 2: FastAPI (backend para la UI)
uvicorn api.main:app --port 8000

# Terminal 3: Chat CLI con el agente
python -m agent.app

# o con LangGraph (confirmación + sesiones persistentes):
python -m agent.app --langgraph
```

Para la **UI LLMation** (requiere .NET 10 + MAUI):

```powershell
cd ui/ProductAgentApp
dotnet run -f net10.0-windows10.0.19041.0
```

---

## Uso de la aplicación

### Chat CLI

Al ejecutar `python -m agent.app`, se abre un chat interactivo en la terminal:

```
============================================================
  Agente RPA - Chat interactivo (create_react_agent)
  Escribe tu petición en lenguaje natural.
  Comandos: 'salir' | 'exit' | 'quit' para terminar.
============================================================

Tú: Dame de alta un producto: Camiseta Negra Roma, precio 19.99, stock 25, categoría camisetas
```

El agente ejecutará automáticamente:
1. `search_procedures` → Busca el procedimiento adecuado en ChromaDB.
2. `extract_parameters` → Extrae los parámetros del mensaje del usuario.
3. `run_workflow` → Abre Chromium y rellena el formulario automáticamente.

### Ejemplos de peticiones (múltiples procedimientos)

| Petición | Procedimiento elegido | Qué hace |
|---|---|---|
| `Dame de alta un producto: Camiseta Roma, 19.99€, 25 uds, camisetas` | `alta_producto_v1` | Busca, extrae, ejecuta alta |
| `Actualiza el stock de la Camiseta Roma a 50 unidades` | `actualizacion_stock_v1` | Busca, extrae, ejecuta actualización |
| `Da de baja el producto Polo Blanco, categoría camisetas, precio 15€` | `baja_producto_v1` | Busca, extrae, ejecuta baja (stock=0) |
| `Registra una sudadera azul a 29.99 euros, 10 unidades` | `alta_producto_v1` | Busca, extrae (falta categoría) → pregunta |
| `¿Qué procedimientos hay disponibles?` | — | Llama a `list_procedures` |

El agente **discrimina** automáticamente entre los 3 workflows usando `search_procedures` y la descripción semántica de cada uno.

### Chat LangGraph (con confirmación)

```
============================================================
  Agente RPA - Chat interactivo (LangGraph)
  (con confirmación antes de ejecutar + sesiones persistentes)

  Opciones de sesión:
  1. Nueva sesión (thread_id automático)
  2. Retomar sesión anterior (introducir thread_id)
============================================================
```

Antes de ejecutar `run_workflow`, el agente muestra los parámetros y pide confirmación:

```
==================================================
  [CONFIRMACIÓN] El agente quiere ejecutar:
  Workflow: alta_producto_v1
  Parámetros: {
      "nombre": "Camiseta Roma",
      "precio": "19.99",
      "stock": "25",
      "categoria": "camisetas"
  }
==================================================
  ¿Confirmar ejecución? (s/n): s
  [CONFIRMACIÓN] Ejecutando workflow...
```

### UI LLMation (MAUI Blazor Hybrid)

La UI LLMation ofrece un chat visual estilo WhatsApp/Telegram conectado a FastAPI. Escribe tu petición, pulsa Enviar, y el agente responde tras ejecutar el RPA.

---

## Recorder de workflows

### ¿Qué es?

El **recorder** es un grabador JavaScript integrado en el formulario web (`web_form/index.html`). Captura las interacciones del usuario sobre el formulario y genera un archivo `.workflow.json` con los pasos grabados.

### ¿Cómo se usa?

1. **Abrir el formulario**: Ejecutar `python -m web_form.server` y navegar a `http://localhost:8080/index.html`.
2. **Activar el recorder**: Pulsar el botón **"Iniciar Grabación"** que aparece en la parte inferior del formulario.
3. **Interactuar**: Rellenar los campos del formulario normalmente.
4. **Detener y exportar**: Pulsar **"Detener"**. Se mostrará el JSON generado y se podrá descargar como archivo `.workflow.json`.
5. **Editar el workflow**: Abrir el JSON descargado, añadir los metadatos (`id`, `titulo`, `descripcion`, `tags`, `param_schema`) y reemplazar los valores concretos por placeholders (`{{nombre}}`, `{{precio}}`, etc.).
6. **Guardar en procedures/**: Copiar el archivo editado a la carpeta `procedures/` y ejecutar `python -m rag.index_procedures` para reindexar.

### Estructura de un workflow

```json
{
  "id": "alta_producto_v1",
  "titulo": "Alta de Producto",
  "descripcion": "Procedimiento para dar de alta un producto...",
  "tags": ["alta", "producto", "formulario"],
  "url": "{{FORM_URL}}",
  "param_schema": {
    "nombre": { "type": "string", "description": "Nombre del producto", "required": true },
    "precio": { "type": "float", "description": "Precio en euros", "required": true },
    "stock":  { "type": "integer", "description": "Unidades disponibles", "required": true },
    "categoria": { "type": "enum", "values": ["camisetas","sudaderas","pantalones","accesorios"], "required": true }
  },
  "steps": [
    { "type": "wait", "ms": 500 },
    { "type": "type", "target": { "by": "css", "value": "#nombre" }, "value": "{{nombre}}" },
    { "type": "click", "target": { "by": "css", "value": "#btn_guardar" } },
    { "type": "wait_for_text", "target": { "by": "css", "value": "#toast" }, "contains": "Guardado" }
  ]
}
```

---

## Decisiones técnicas: LangChain vs LangGraph

### ¿Por qué `create_react_agent` como base?

`create_react_agent` (LangGraph prebuilt) construye internamente un grafo LangGraph con un bucle ReAct. Es la opción más directa para un agente con tools porque:

- Registra las tools y las expone al LLM automáticamente.
- Gestiona el bucle tool-call → result → tool-call → ... → respuesta.
- Soporta checkpointer para memoria multi-turno.
- Soporta middleware para observabilidad.

### ¿Por qué también LangGraph explícito?

Se implementa `agent/graph_agent.py` como mejora obligatoria y base para las mejoras opcionales:

- **StateGraph** con `MessagesState` (estado tipado).
- **3 nodos**: `agent` (LLM decide), `tools` (ejecuta tools), `confirm` (human-in-the-loop).
- **Edges condicionales**: `should_continue` decide si hay más tool calls, confirmación o respuesta final.
- **SqliteSaver** para persistencia de sesiones.
- **Trazas [GRAPH]** visibles en consola para cada nodo.

---

## Mejora obligatoria: LangGraph

### Implementación

El módulo `agent/graph_agent.py` implementa el agente como un `StateGraph` con:

```
                 ┌──────────┐
                 │  START   │
                 └────┬─────┘
                      │
                      ▼
              ┌───────────────┐
              │   agent       │  ← LLM decide tools o respuesta
              │ (bind_tools)  │
              └───────┬───────┘
                      │
              ┌───────┴───────┐
              │ should_continue│  ← Edge condicional
              └───┬───┬───┬───┘
         confirm  │   │   │ end
                  │   │   ▼
                  ▼   │ ┌─────┐
          ┌──────────┐│ │ END │
          │ confirm  ││ └─────┘
          │ (human   ││
          │  in the  ││
          │  loop)   ││
          └──┬───┬───┘│
         ok  │   │ no │
             ▼   └──► agent (cancelado)
      ┌──────────┐
      │  tools   │
      │ (ejecuta)│
      └────┬─────┘
           │
           └──► agent (vuelve al LLM)
```

---

## Mejoras opcionales implementadas

### A) Múltiples procedimientos con discriminación real

Se incluyen **3 workflows** en `procedures/`:

| Workflow | Descripción | Tags |
|---|---|---|
| `alta_producto_v1` | Alta de producto nuevo | alta, producto, inventario |
| `actualizacion_stock_v1` | Actualización de stock de producto existente | actualizar, stock, modificar |
| `baja_producto_v1` | Baja de producto (stock = 0) | baja, eliminar, borrar |

El agente usa `search_procedures` para discriminar semánticamente cuál workflow usar según la petición del usuario, incluso ante peticiones ambiguas.

### B) Human-in-the-loop (confirmación antes de ejecutar)

En el modo LangGraph (`--langgraph`), antes de ejecutar `run_workflow`, el flujo pasa por un nodo de **confirmación** que:

1. Muestra el workflow y los parámetros extraídos al usuario.
2. Pide confirmación (`¿Confirmar ejecución? s/n`).
3. Si el usuario confirma → ejecuta el workflow vía el nodo `tools`.
4. Si el usuario cancela → devuelve un mensaje de cancelación al nodo `agent`.

Esto se implementa mediante edges condicionales en LangGraph:
- `should_continue`: detecta si hay una llamada `run_workflow` pendiente → redirige a `confirm`.
- `after_confirmation`: si hay `ToolMessage` de cancelación → vuelve a `agent`, si no → va a `tools`.

### C) Persistencia de sesiones con SqliteSaver

En el modo LangGraph, el checkpointer usa **SqliteSaver** en vez de `InMemorySaver`:

- La base de datos se guarda en `langgraph_sessions.db` en la raíz del proyecto.
- El historial de conversación sobrevive al cierre del programa.
- Al iniciar, el usuario puede:
  - **Crear una nueva sesión** (thread_id automático).
  - **Retomar una sesión anterior** introduciendo el thread_id que se le asignó.
- Esto permite cerrar la aplicación y continuar la conversación más tarde.