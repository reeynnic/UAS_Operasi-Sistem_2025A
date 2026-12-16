from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Path, Query, Request, UploadFile, status
from fastapi.responses import FileResponse, HTMLResponse

from app.config import ALLOWED_CONTENT_TYPES, INDEX_HTML_PATH, RICE_VARIETIES
from app.schemas import AnalyzeResponse, GatewayStatusResponse, HealthResponse
from app.services.orchestrator import OryzAIOrchestrator

router = APIRouter()


def _get_orchestrator(request: Request) -> OryzAIOrchestrator:
  orchestrator: OryzAIOrchestrator | None = getattr(request.app.state, "orchestrator", None)
  if orchestrator is None:
    raise HTTPException(
      status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
      detail="API Gateway belum siap digunakan.",
    )
  return orchestrator


@router.get("/", include_in_schema=False, response_model=None)
def serve_web_ui() -> FileResponse | HTMLResponse:
  if INDEX_HTML_PATH.exists():
    return FileResponse(INDEX_HTML_PATH)
  return HTMLResponse(
    "<h3>OryzAI API Gateway Aktif</h3>"
    "<p>Halaman UI akan diisi di Sesi 2. Cek API sementara di <a href='/docs'>/docs</a>.</p>"
  )


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(request: Request) -> HealthResponse:
  ready = getattr(request.app.state, "orchestrator", None) is not None
  return HealthResponse(status="ok" if ready else "degraded", gateway_ready=ready)


@router.get("/api/status", response_model=GatewayStatusResponse, tags=["System"])
async def check_cluster_status(request: Request) -> GatewayStatusResponse:
  orchestrator = _get_orchestrator(request)
  return await orchestrator.check_downstream_services()


@router.get("/api/varieties", response_model=list[str], tags=["Reference"])
def list_rice_varieties() -> list[str]:
  return RICE_VARIETIES


@router.post("/api/analyze", response_model=AnalyzeResponse, tags=["OryzAI Analysis"])
async def analyze_rice_photo(
  request: Request,
  file: UploadFile = File(..., description="Foto sampel taburan beras"),
  claimed_label: str | None = Form(default=None, description="Klaim varietas di kemasan (opsional)"),
  location_name: str | None = Form(default=None, description="Nama lokasi sidak / pedagang (opsional)"),
  brand_name: str | None = Form(default=None, description="Nama merek beras (opsional)"),
  save_history: bool = Form(default=True, description="Simpan hasil ke riwayat"),
) -> AnalyzeResponse:
  content_type = (file.content_type or "image/png").lower()
  if file.content_type and content_type not in ALLOWED_CONTENT_TYPES:
    raise HTTPException(
      status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
      detail=f"Tipe file '{file.content_type}' tidak didukung.",
    )

  image_bytes = await file.read()
  if not image_bytes:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail="File gambar kosong.",
    )

  orchestrator = _get_orchestrator(request)
  return await orchestrator.analyze_sample(
    filename=file.filename or "uploaded_sample.png",
    content_type=content_type,
    image_bytes=image_bytes,
    claimed_label=claimed_label,
    location_name=location_name,
    brand_name=brand_name,
    save_history=save_history,
  )


@router.get("/api/reports", tags=["History"])
async def get_history_reports(
  request: Request,
  limit: int = Query(default=20, ge=1, le=100),
  location_name: str | None = Query(default=None),
  screening_status: str | None = Query(default=None),
) -> dict[str, Any]:
  orchestrator = _get_orchestrator(request)
  return await orchestrator.fetch_reports(
    limit=limit,
    location_name=location_name,
    screening_status=screening_status,
  )


@router.get("/api/reports/{report_id}", tags=["History"])
async def get_history_report_detail(
  request: Request,
  report_id: int = Path(..., ge=1),
) -> dict[str, Any]:
  orchestrator = _get_orchestrator(request)
  return await orchestrator.fetch_report_detail(report_id)