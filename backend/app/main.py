from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.database import Base, engine
from app.memory.hindsight_service import hindsight_service
from app.routes import auth, chat, device, diagnosis, diagnostics, incidents, memory, solutions
from app.services.groq_service import groq_service

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure SQLite tables exist on startup
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="FixMate AI API",
    description="Personalized AI Laptop Troubleshooting Agent powered by Hindsight Persistent Memory & Groq",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(device.router)
app.include_router(chat.router)
app.include_router(diagnosis.router)
app.include_router(diagnostics.router)
app.include_router(solutions.router)
app.include_router(incidents.router)
app.include_router(memory.router)


@app.get("/api/health")
async def health_check():
    hindsight = await hindsight_service.health_status()
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "groq_configured": groq_service.is_configured(),
        "groq_model": settings.GROQ_MODEL,
        "hindsight": hindsight,
    }
