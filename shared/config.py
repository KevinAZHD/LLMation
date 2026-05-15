# Configuración centralizada del proyecto.

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "http://localhost:1234/v1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "lm-studio")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "local-model")
FORM_URL = os.getenv("FORM_URL", "http://localhost:8080/index.html")

PROCEDURES_DIR = (BASE_DIR / os.getenv("PROCEDURES_DIR", "procedures")).resolve()
CHROMA_DIR = (BASE_DIR / os.getenv("CHROMA_DIR", "rag/chroma_db")).resolve()

RPA_HEADLESS = os.getenv("RPA_HEADLESS", "false").lower() in {"1", "true", "yes", "y"}
