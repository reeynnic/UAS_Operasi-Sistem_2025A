from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.services.segmenter import RiceSegmenter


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

app.include_router(router)