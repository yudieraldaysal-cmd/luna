"""FastAPI server for Luna Web Interface."""

import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from luna import config
from luna.api.routes import text, status, personality, mode, voice, files
from luna.service import LunaService


# Global service instance
_luna_service: LunaService | None = None
_start_time = time.time()


def create_luna_service() -> LunaService:
    """Create and configure LunaService with all dependencies."""
    from luna.domain.router import Router
    from luna.domain.conversation import ConversationHistory
    from luna.phrase_defaults import default_phrase_source
    from luna.tools.executor import Executor

    router = Router(lang=config.LANG)
    executor = Executor()
    phrases = default_phrase_source(router)

    # Try to load local model
    model = None
    history = None
    try:
        from luna.llm.llama_cpp_model import LlamaCppModel
        from luna.config import LLM_MODEL_PATH, LLM_CONTEXT_TOKENS, LLM_HISTORY_TURNS

        model = LlamaCppModel.load(LLM_MODEL_PATH, n_ctx=LLM_CONTEXT_TOKENS)
        if model:
            history = ConversationHistory(LLM_HISTORY_TURNS)
    except Exception as e:
        print(f"[api] Local model not loaded: {e}")

    return LunaService(
        router=router,
        executor=executor,
        model=model,
        history=history,
        phrases=phrases,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _luna_service
    _luna_service = create_luna_service()
    yield
    # Cleanup on shutdown
    _luna_service = None


def get_luna_service() -> LunaService:
    """Dependency to get LunaService instance."""
    if _luna_service is None:
        raise RuntimeError("LunaService not initialized")
    return _luna_service


app = FastAPI(
    title="Luna Web API",
    description="REST + WebSocket API for Luna AI Assistant",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Override dependencies
from luna.api.routes.text import get_service as get_text_service
from luna.api.routes.status import get_service as get_status_service
from luna.api.routes.personality import get_service as get_personality_service
from luna.api.routes.mode import get_service as get_mode_service
from luna.api.routes.voice import get_service as get_voice_service
from luna.api.routes.files import get_service as get_files_service

app.dependency_overrides[get_text_service] = get_luna_service
app.dependency_overrides[get_status_service] = get_luna_service
app.dependency_overrides[get_personality_service] = get_luna_service
app.dependency_overrides[get_mode_service] = get_luna_service
app.dependency_overrides[get_voice_service] = get_luna_service
app.dependency_overrides[get_files_service] = get_luna_service


# Include routers
app.include_router(text.router)
app.include_router(status.router)
app.include_router(personality.router)
app.include_router(mode.router)
app.include_router(voice.router)
app.include_router(files.router)


# Health check
@app.get("/health")
async def health():
    return {"status": "ok", "service": "luna-web-api"}


# Serve frontend static files
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent.parent / "web" / "dist"

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
else:
    @app.get("/")
    async def root():
        return {
            "message": "Luna Web API running",
            "frontend": "not built yet",
            "docs": "/docs",
            "api": "/api/status",
        }


# Catch-all for SPA routing (must be last)
@app.get("/{full_path:path}")
async def spa_catch_all(full_path: str, request: Request):
    if FRONTEND_DIR.exists():
        index_file = FRONTEND_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
    return {"message": "Luna Web API", "path": full_path}


def create_app() -> FastAPI:
    """Factory function for testing."""
    return app


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "luna.api.server:app",
        host=getattr(config, "WEB_HOST", "0.0.0.0"),
        port=getattr(config, "WEB_PORT", 8080),
        reload=True,
    )
