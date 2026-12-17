from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import HTTP_TIMEOUT_SECONDS, STATIC_DIR
from app.services.orchestrator import OryzAIOrchestrator

from app.metrics import setup_metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
  client = httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS)
  app.state.orchestrator = OryzAIOrchestrator(client=client)
  yield
  app.state.orchestrator = None
  await client.aclose()


app = FastAPI(
  title="OryzAI API Gateway & Web Frontend",
  description="Pintu masuk utama aplikasi OryzAI untuk analisis komposisi dan deteksi indikasi beras oplosan.",
  version="1.0.0",
  lifespan=lifespan,
)

setup_metrics(app, "frontend")

STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(router)