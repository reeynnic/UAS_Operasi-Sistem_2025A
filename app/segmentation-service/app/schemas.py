from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
  status: str = Field(..., examples=["ok"])
  service_ready: bool = Field(..., examples=[True])


class BoundingBox(BaseModel):
  x: int = Field(..., ge=0, examples=[130])
  y: int = Field(..., ge=0, examples=[147])
  width: int = Field(..., gt=0, examples=[92])
  height: int = Field(..., gt=0, examples=[175])


class GrainCrop(BaseModel):
  grain_id: int = Field(..., ge=1, examples=[1])
  bbox: BoundingBox
  area_px: float = Field(..., gt=0.0, examples=[11959.0])
  crop_base64: str | None = Field(
    default=None,
    description="Potongan gambar butir 224x224 PNG berlatar hitam dalam format Base64",
  )


class SegmentationResponse(BaseModel):
  filename: str = Field(..., examples=["Beras1.png"])
  image_width: int = Field(..., gt=0, examples=[1163])
  image_height: int = Field(..., gt=0, examples=[407])
  total_grains: int = Field(..., ge=0, examples=[3])
  annotated_image_base64: str | None = Field(
    default=None,
    description="Foto asli dengan garis kontur & nomor urut butir (PNG Base64)",
  )
  grains: list[GrainCrop]