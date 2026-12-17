from typing import Literal

from pydantic import BaseModel, Field

ScreeningStatus = Literal[
  "SESUAI",
  "INDIKASI_CAMPURAN_RINGAN",
  "INDIKASI_OPLOSAN",
  "TANPA_KLAIM_LABEL",
]


class HealthResponse(BaseModel):
  status: str = Field(..., examples=["ok"])
  db_ready: bool = Field(..., examples=[True])
  total_saved_reports: int = Field(..., ge=0, examples=[5])


class GrainPredictionInput(BaseModel):
  grain_id: int = Field(..., ge=1, examples=[1])
  predicted_class: str = Field(..., min_length=1, examples=["10_Lal_Aush"])
  confidence: float = Field(..., ge=0.0, le=1.0, examples=[0.8628])


class AggregateRequest(BaseModel):
  filename: str = Field(default="uploaded_sample.png", examples=["sampel_pasar_A.jpg"])
  claimed_label: str | None = Field(
    default=None,
    examples=["10_Lal_Aush"],
    description="Varietas yang tercantum di label kemasan (opsional)",
  )
  location_name: str | None = Field(
    default=None,
    examples=["Pasar Wonokromo - Toko Sumber Beras"],
    description="Lokasi sidak atau nama pedagang (opsional)",
  )
  brand_name: str | None = Field(
    default=None,
    examples=["Beras Makmur 5kg"],
    description="Nama merek beras pada kemasan (opsional)",
  )
  save_history: bool = Field(
    default=True,
    description="Simpan laporan ini ke database riwayat pengecekan",
  )
  predictions: list[GrainPredictionInput] = Field(
    ...,
    min_length=1,
    description="Daftar hasil klasifikasi tiap butir dari Classification Service",
  )


class VarietyComposition(BaseModel):
  variety: str = Field(..., examples=["10_Lal_Aush"])
  count: int = Field(..., ge=1, examples=[17])
  percentage: float = Field(..., ge=0.0, le=100.0, examples=[85.0])
  mean_confidence: float = Field(..., ge=0.0, le=1.0, examples=[0.8912])


class LabelCheckResult(BaseModel):
  claimed_label: str = Field(..., examples=["10_Lal_Aush"])
  matched_count: int = Field(..., ge=0, examples=[17])
  other_count: int = Field(..., ge=0, examples=[3])
  match_percentage: float = Field(..., ge=0.0, le=100.0, examples=[85.0])
  other_percentage: float = Field(..., ge=0.0, le=100.0, examples=[15.0])
  status: ScreeningStatus = Field(..., examples=["INDIKASI_CAMPURAN_RINGAN"])
  summary: str = Field(
    ...,
    examples=[
      "85.0% sesuai label 10_Lal_Aush (17/20 butir), 15.0% terdeteksi sebagai varietas lain."
    ],
  )


class ReportResponse(BaseModel):
  report_id: int | None = Field(default=None, examples=[1])
  created_at: str = Field(..., examples=["2026-12-16T14:35:00+07:00"])
  filename: str
  location_name: str | None = None
  brand_name: str | None = None
  total_grains: int = Field(..., ge=1, examples=[20])
  dominant_variety: str = Field(..., examples=["10_Lal_Aush"])
  dominant_percentage: float = Field(..., ge=0.0, le=100.0, examples=[85.0])
  mean_confidence: float = Field(..., ge=0.0, le=1.0, examples=[0.8745])
  low_confidence_count: int = Field(..., ge=0, examples=[1])
  screening_status: ScreeningStatus = Field(..., examples=["INDIKASI_CAMPURAN_RINGAN"])
  summary_text: str
  label_check: LabelCheckResult | None = None
  composition: list[VarietyComposition]


class ReportSummaryItem(BaseModel):
  report_id: int
  created_at: str
  filename: str
  location_name: str | None = None
  brand_name: str | None = None
  claimed_label: str | None = None
  total_grains: int
  dominant_variety: str
  dominant_percentage: float
  match_percentage: float | None = None
  screening_status: ScreeningStatus
  summary_text: str


class HistoryListResponse(BaseModel):
  total_records: int
  avg_match_percentage: float | None = Field(
    default=None,
    description="Rata-rata tingkat kesesuaian label pada hasil pencarian untuk pantauan tren",
  )
  oplosan_indication_count: int = Field(
    ...,
    description="Jumlah temuan berstatus INDIKASI_OPLOSAN pada hasil pencarian",
  )
  items: list[ReportSummaryItem]