from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import settings
from .routers import (
    auth,
    carte,
    dao_etapes,
    daos,
    dashboard,
    documents,
    etapes,
    imports,
    paps,
    parcelle_etapes,
    parcelles,
    plaintes,
    rapports,
    recensements,
    referentiel,
    sites,
    synthese,
)
from .seed import ensure_admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_admin()
    yield


app = FastAPI(
    title="Suivi Foncier PAAEP - API",
    description="Plateforme DAO & Foncier AEP (PAAEP - MEAH / JIRAMA / UGP)",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (
    auth.router,
    referentiel.router,
    daos.router,
    dao_etapes.router,
    sites.router,
    synthese.router,
    parcelles.router,
    parcelle_etapes.router,
    paps.router,
    etapes.router,
    recensements.router,
    plaintes.router,
    documents.router,
    dashboard.router,
    carte.router,
    rapports.router,
    imports.router,
):
    app.include_router(r)


@app.get("/api/health")
def health():
    return {"status": "ok", "version": __version__}
