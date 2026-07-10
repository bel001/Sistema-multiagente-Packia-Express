from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .config import settings
from .database import Base, engine, SessionLocal
from .seed import seed_data
from .routers import auth, packages, automation, chat, admin, notifications, tickets


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="PackIA Express API",
    version="4.3.0",
    description="API operativa para automatización inteligente multiagente de paquetería con flujo de negocio, HITL y trazabilidad",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list({settings.frontend_url, *[o.strip() for o in settings.cors_allow_origins.split(",") if o.strip()]}),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(packages.router)
app.include_router(automation.router)
app.include_router(chat.router)
app.include_router(admin.router)
app.include_router(notifications.router)
app.include_router(tickets.router)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "version": "4.3.0", "app_mode": settings.app_mode, "llm_provider": settings.llm_provider}


@app.get("/ready", tags=["system"])
def readiness():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    finally:
        db.close()
