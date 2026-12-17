import base64

from fastapi import APIRouter, File, HTTPException, Query, Request, Response, UploadFile, status

from app.config import ALLOWED_CONTENT_TYPES
from app.schemas import BoundingBox, GrainCrop, HealthResponse, SegmentationResponse
from app.services.cropper import (
  crop_grain_to_black_square,
  draw_annotated_image,
  encode_png_bytes,
)
from app.services.segmenter import RiceSegmenter
from app.metrics import GRAINS_PER_PHOTO

router = APIRouter()


def _get_segmenter(request: Request) -> RiceSegmenter:
  segmenter: RiceSegmenter | None = getattr(request.app.state, "segmenter", None)
  if segmenter is None:
    raise HTTPException(
      status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
      detail="Service segmentasi belum siap digunakan.",
    )
  return segmenter


async def _read_validated_image(file: UploadFile, segmenter: RiceSegmenter):
  if file.content_type and file.content_type.lower() not in ALLOWED_CONTENT_TYPES:
    raise HTTPException(
      status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
      detail=f"Tipe file '{file.content_type}' tidak didukung. Gunakan JPG, PNG, BMP, atau WEBP.",
    )

  image_bytes = await file.read()
  if not image_bytes:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail="File gambar kosong.",
    )

  try:
    return segmenter.decode_image(image_bytes)
  except ValueError as exc:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail=str(exc),
    ) from exc


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(request: Request) -> HealthResponse:
  segmenter: RiceSegmenter | None = getattr(request.app.state, "segmenter", None)
  is_ready = segmenter is not None
  return HealthResponse(
    status="ok" if is_ready else "degraded",
    service_ready=is_ready,
  )


@router.post("/segment", response_model=SegmentationResponse, tags=["Segmentation"])
async def segment_rice_sample(
  request: Request,
  file: UploadFile = File(..., description="Foto sampel taburan beras (JPG, PNG, BMP, WEBP)"),
  include_crops: bool = Query(
    default=True,
    description="Sertakan potongan gambar Base64 (224x224) tiap butir",
  ),
  include_annotated: bool = Query(
    default=True,
    description="Sertakan foto asli beranotasi kotak & nomor butir (Base64)",
  ),
) -> SegmentationResponse:
  segmenter = _get_segmenter(request)
  img_bgr = await _read_validated_image(file, segmenter)
  img_h, img_w = img_bgr.shape[:2]

  detected_grains, _ = segmenter.detect(img_bgr)

  annotated_b64: str | None = None
  if include_annotated:
    annotated_img = draw_annotated_image(img_bgr, detected_grains)
    annotated_b64 = base64.b64encode(encode_png_bytes(annotated_img)).decode("ascii")

  grain_items: list[GrainCrop] = []
  for grain in detected_grains:
    x, y, w, h = grain.bbox
    crop_b64: str | None = None
    if include_crops:
      crop_img = crop_grain_to_black_square(img_bgr, grain)
      crop_b64 = base64.b64encode(encode_png_bytes(crop_img)).decode("ascii")

    grain_items.append(
      GrainCrop(
        grain_id=grain.grain_id,
        bbox=BoundingBox(x=x, y=y, width=w, height=h),
        area_px=grain.area_px,
        crop_base64=crop_b64,
      )
    )

  GRAINS_PER_PHOTO.observe(len(grain_items))
  
  return SegmentationResponse(
    filename=file.filename or "uploaded_sample.png",
    image_width=img_w,
    image_height=img_h,
    total_grains=len(grain_items),
    annotated_image_base64=annotated_b64,
    grains=grain_items,
  )


@router.post(
  "/segment/preview",
  responses={200: {"content": {"image/png": {}}}},
  tags=["Segmentation"],
)
async def preview_segmented_image(
  request: Request,
  file: UploadFile = File(..., description="Foto sampel taburan beras untuk dilihat hasil anotasinya"),
) -> Response:
  segmenter = _get_segmenter(request)
  img_bgr = await _read_validated_image(file, segmenter)
  detected_grains, _ = segmenter.detect(img_bgr)
  annotated_img = draw_annotated_image(img_bgr, detected_grains)
  return Response(content=encode_png_bytes(annotated_img), media_type="image/png")