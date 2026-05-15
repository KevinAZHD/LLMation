@echo off
chcp 65001 >nul
title LLMation - RPA+RAG+LangChain Agent
setlocal
set "PY=%CD%\.venv\Scripts\python.exe"
echo.
echo ====================================================
echo        LLMation - Entorno Autonomo RPA
echo ====================================================
echo.
echo Iniciando servicios...
echo.

if not exist "%PY%" (
    echo [ERROR] No se encontro el Python del entorno virtual en .venv\
    echo Crea el entorno e instala las dependencias antes de arrancar.
    pause
    exit /b 1
)

echo Comprobando dependencias Python...
"%PY%" -c "import langchain; import langchain_core; import langchain_openai; import langchain_chroma; import langchain_huggingface; import langgraph; import fastapi; import uvicorn; import chromadb; import sentence_transformers; import playwright" >nul 2>&1
if errorlevel 1 (
    echo Dependencias incompletas. Instalando requirements.txt...
    "%PY%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] No se pudieron instalar las dependencias.
        pause
        exit /b 1
    )
    echo Dependencias instaladas correctamente.
)
echo Dependencias OK.

echo Comprobando Chromium de Playwright...
"%PY%" -m playwright install chromium >nul
if errorlevel 1 (
    echo [ERROR] No se pudo instalar o comprobar Chromium de Playwright.
    pause
    exit /b 1
)
echo Chromium OK.

echo Indexando procedimientos RAG...
"%PY%" -m rag.index_procedures
if errorlevel 1 (
    echo [ERROR] No se pudieron indexar los procedimientos.
    pause
    exit /b 1
)
echo RAG OK.

echo [1/3] Levantando Servidor de Formulario Web (Puerto 8080)...
start "LLMation Web Form" cmd /k ""%PY%" -m web_form.server"
timeout /t 2 /nobreak >nul

echo [2/3] Levantando FastAPI Backend (Puerto 8000)...
start "LLMation FastAPI" cmd /k ""%PY%" -m uvicorn api.main:app --port 8000"
echo Esperando a que FastAPI responda...
for /L %%i in (1,1,30) do (
    "%PY%" -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2).read()" >nul 2>&1
    if not errorlevel 1 goto api_ok
    timeout /t 1 /nobreak >nul
)
echo [AVISO] FastAPI aun no responde en localhost:8000. Revisa la ventana "LLMation FastAPI".
goto menu

:api_ok
echo FastAPI lista en http://localhost:8000

:menu
echo.
echo [3/3] Como quieres interactuar con el agente?
echo 1. Interfaz Grafica (MAUI LLMation)
echo 2. Consola (Agent CLI - LangChain base)
echo 3. Consola (Agent CLI - LangGraph)
echo 4. Salir
echo.
set /p opt="Elige una opcion (1-4): "

if "%opt%"=="1" goto opt1
if "%opt%"=="2" goto opt2
if "%opt%"=="3" goto opt3
if "%opt%"=="4" goto opt4
echo.
echo Opcion no valida, intenta de nuevo.
goto menu

:opt1
echo.
echo Iniciando Interfaz Grafica (MAUI)...
start "LLMation UI" cmd /k "cd /d ui\ProductAgentApp && dotnet run -f net10.0-windows10.0.19041.0"
goto menu

:opt2
echo.
echo Iniciando Consola interactiva (create_react_agent)...
"%PY%" -m agent.app
echo.
pause
goto menu

:opt3
echo.
echo Iniciando Consola interactiva (LangGraph)...
"%PY%" -m agent.app --langgraph
echo.
pause
goto menu

:opt4
echo.
echo Saliendo... Cerrando servicios en segundo plano.
taskkill /FI "WINDOWTITLE eq LLMation Web Form" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq LLMation FastAPI" /T /F >nul 2>&1
exit /b 0
