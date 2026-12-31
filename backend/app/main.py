"""Point d'entrée de l'API : assemble les modules et sert les photos envoyées par l'admin."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import admin, auth, bookings, catalog, config
from .db import initialize


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize()
    yield


config.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="Appart3D API", version="2.0.0", lifespan=lifespan)
for module in (auth, catalog, bookings, admin):
    app.include_router(module.router)
app.mount("/media", StaticFiles(directory=config.MEDIA_DIR), name="media")


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}
