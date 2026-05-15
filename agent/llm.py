# Factory del modelo LLM compatible con OpenAI API / LM Studio.

from __future__ import annotations

from langchain_openai import ChatOpenAI

from shared.config import OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL


def build_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model=OPENAI_MODEL,
        base_url=OPENAI_BASE_URL,
        api_key=OPENAI_API_KEY,
        temperature=0,
    )
