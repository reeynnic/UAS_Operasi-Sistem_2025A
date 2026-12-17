from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.config import DB_PATH
from app.services.aggregator import RiceAggregator
from app.services.repository import ReportRepository

from app.metrics import setup_metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
  # Startup: siapkan penghitung komposisi & koneksi SQLite riwayat
  app.state.aggregator = RiceAggregator()
  app.state.repository = ReportRepository(db_path=DB_PATH)
  yield
  # Shutdown: bersihkan referensi
  app.state.aggregator = None
  app.state.repository = None


app = FastAPI(
  title="OryzAI Aggregation & Reporting API",
  description="Service perhitungan komposisi varietas beras, evaluasi kesesuaian label kemasan, dan pencatatan riwayat pengecekan.",
  version="1.0.0",
  lifespan=lifespan,
)

setup_metrics(app, "aggregation-service")

app.include_router(router)