import httpx

from app.agents.schemas import Analysis, Classification, Plan, Verdict
from app.core.config import get_settings

SCHEMAS = {"classify": Classification, "analyze": Analysis, "recommend": Plan, "verify": Verdict}


def ollama_llm(agent: str, prompt: str) -> str:
    settings = get_settings()
    response = httpx.post(
        f"{settings.ollama_base_url}/api/chat",
        json={
            "model": settings.llm_model,
            "messages": [{"role": "user", "content": prompt}],
            "format": SCHEMAS[agent].model_json_schema(),
            "options": {"temperature": 0.2, "num_ctx": 8192},
            "stream": False,
        },
        timeout=300,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def get_llm():
    return ollama_llm
