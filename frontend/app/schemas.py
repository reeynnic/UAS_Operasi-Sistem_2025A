from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
  status: str = Field(..., examples=["ok"])
  gateway_ready: bool = Field(..., examples=[True])


class ServiceHealthItem(BaseModel):
  name: str
  url: str
  online: bool
  detail: dict[str, Any] | str | None = None


class GatewayStatusResponse(BaseModel):
  gateway: str = "ok"
  all_services_online: bool
  services: list[ServiceHealthItem]


class AnalyzeGrainDetail(BaseModel):
  grain_id: int
  bbox: dict[str, int]
  area_px: float
  predicted_class: str
  confidence: float
  top_predictions: list[dict[str, Any]]
  crop_base64: str | None = None


class AnalyzeResponse(BaseModel):
  filename: str
  elapsed_ms: float = Field(..., description="Total waktu eksekusi end-to-end dalam milidetik")
  image_width: int
  image_height: int
  total_grains: int
  message: str | None = None
  annotated_image_base64: str | None = None
  grains: list[AnalyzeGrainDetail]
  report: dict[str, Any] | None = None