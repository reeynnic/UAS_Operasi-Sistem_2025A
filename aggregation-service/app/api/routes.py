from fastapi import APIRouter, HTTPException, Path, Query, Request, status

from app.config import DEFAULT_HISTORY_LIMIT, MAX_HISTORY_LIMIT
from app.schemas import (
  AggregateRequest,
  HealthResponse,
  HistoryListResponse,
  ReportResponse,
  ScreeningStatus,
)
from app.services.aggregator import RiceAggregator
from app.services.repository import ReportRepository

router = APIRouter()


def _get_services(request: Request) -> tuple[RiceAggregator, ReportRepository]:
  aggregator: RiceAggregator | None = getattr(request.app.state, "aggregator", None)
  repository: ReportRepository | None = getattr(request.app.state, "repository", None)
  if aggregator is None or repository is None:
    raise HTTPException(
      status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
      detail="Service agregasi & pelaporan belum siap digunakan.",
    )
  return aggregator, repository


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(request: Request) -> HealthResponse:
  repository: ReportRepository | None = getattr(request.app.state, "repository", None)
  if repository is None:
    return HealthResponse(status="degraded", db_ready=False, total_saved_reports=0)

  db_ok, total_reports = repository.check_health()
  return HealthResponse(
    status="ok" if db_ok else "degraded",
    db_ready=db_ok,
    total_saved_reports=total_reports,
  )


@router.post("/aggregate", response_model=ReportResponse, tags=["Aggregation"])
def create_aggregation_report(
  request: Request,
  payload: AggregateRequest,
) -> ReportResponse:
  aggregator, repository = _get_services(request)
  report = aggregator.build_report(payload)

  if payload.save_history:
    report = repository.save_report(report)

  return report


@router.get("/reports", response_model=HistoryListResponse, tags=["Reporting & History"])
def list_saved_reports(
  request: Request,
  limit: int = Query(
    default=DEFAULT_HISTORY_LIMIT,
    ge=1,
    le=MAX_HISTORY_LIMIT,
    description="Jumlah maksimum riwayat pengecekan yang ditampilkan",
  ),
  location_name: str | None = Query(
    default=None,
    description="Filter pencarian nama lokasi sidak / toko (opsional)",
  ),
  screening_status: ScreeningStatus | None = Query(
    default=None,
    description="Filter berdasarkan status hasil screening (opsional)",
  ),
) -> HistoryListResponse:
  _, repository = _get_services(request)
  return repository.list_reports(
    limit=limit,
    location_name=location_name,
    screening_status=screening_status,
  )


@router.get(
  "/reports/{report_id}",
  response_model=ReportResponse,
  tags=["Reporting & History"],
)
def get_report_detail(
  request: Request,
  report_id: int = Path(..., ge=1, description="ID laporan riwayat pengecekan"),
) -> ReportResponse:
  _, repository = _get_services(request)
  report = repository.get_report_by_id(report_id)
  if report is None:
    raise HTTPException(
      status_code=status.HTTP_404_NOT_FOUND,
      detail=f"Laporan dengan ID {report_id} tidak ditemukan.",
    )
  return report