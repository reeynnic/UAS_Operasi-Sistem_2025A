from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.services.segmenter import RiceSegmenter

from app.metrics import setup_metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
  # Startup: siapkan instance segmenter di memori aplikasi
  app.state.segmenter = RiceSegmenter()
  yield
  # Shutdown: bersihkan referensi
  app.state.segmenter = None


app = FastAPI(
  title="OryzAI Rice Segmentation API",
  description="Service Computer Vision (OpenCV) untuk deteksi jumlah butir beras dan pemotongan tiap butir.",
  version="1.0.0",
  lifespan=lifespan,
)

setup_metrics(app, "segmentation-service")

app.include_router(router)