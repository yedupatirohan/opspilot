from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    """Liveness only. Dependency checks are added with each service."""
    return {"status": "ok", "app": settings.app_name, "model": settings.llm_model}
