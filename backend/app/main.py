"""EchoLearn -- FastAPI application entry point."""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("EchoLearn starting up", env=settings.app_env)
    yield
    logger.info("EchoLearn shutting down")


app = FastAPI(
    title="EchoLearn API",
    description="Voice-powered AI tutor that adapts to every age",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and register routers
from app.api.routes.auth import router as auth_router  # noqa: E402
from app.api.routes.family import router as family_router  # noqa: E402
from app.api.routes.ask import router as ask_router  # noqa: E402
from app.api.routes.story import router as story_router  # noqa: E402
from app.api.routes.quiz import router as quiz_router  # noqa: E402
from app.api.routes.progress import router as progress_router  # noqa: E402
from app.api.routes.voice import router as voice_router  # noqa: E402

app.include_router(auth_router, prefix="/api")
app.include_router(family_router, prefix="/api")
app.include_router(ask_router, prefix="/api")
app.include_router(story_router, prefix="/api")
app.include_router(quiz_router, prefix="/api")
app.include_router(progress_router, prefix="/api")
app.include_router(voice_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "0.1.0"}
