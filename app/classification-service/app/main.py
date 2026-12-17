from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.config import CLASS_NAMES_PATH, IMG_SIZE, MODEL_PATH
from app.services.predictor import RicePredictor

from app.metrics import setup_metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
  # Startup: muat model TFLite sekali saja ke memori aplikasi
  app.state.predictor = RicePredictor(
    model_path=MODEL_PATH,
    class_names_path=CLASS_NAMES_PATH,
    img_size=IMG_SIZE,
  )
  yield
  # Shutdown: bersihkan referensi
  app.state.predictor = None


app = FastAPI(
  title="Rice Variety Classifier API",
  description="API inferensi klasifikasi 20 varietas padi/beras berbasis MobileNetV2 (TFLite).",
  version="1.0.0",
  lifespan=lifespan,
)

setup_metrics(app, "classification-service")

app.include_router(router)