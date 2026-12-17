from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile, status

from app.config import ALLOWED_CONTENT_TYPES, DEFAULT_TOP_K, MAX_TOP_K
from app.schemas import HealthResponse, PredictionResponse
from app.services.predictor import RicePredictor

router = APIRouter()


def _get_predictor(request: Request) -> RicePredictor:
  predictor: RicePredictor | None = getattr(request.app.state, "predictor", None)
  if predictor is None:
    raise HTTPException(
      status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
      detail="Model belum siap digunakan.",
    )
  return predictor


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(request: Request) -> HealthResponse:
  predictor: RicePredictor | None = getattr(request.app.state, "predictor", None)
  is_loaded = predictor is not None
  return HealthResponse(
    status="ok" if is_loaded else "degraded",
    model_loaded=is_loaded,
    num_classes=len(predictor.class_names) if is_loaded else 0,
  )


@router.post("/predict", response_model=PredictionResponse, tags=["Inference"])
async def predict_rice_variety(
  request: Request,
  file: UploadFile = File(..., description="File gambar beras/padi (JPG, PNG, BMP, WEBP)"),
  top_k: int = Query(
    default=DEFAULT_TOP_K,
    ge=1,
    le=MAX_TOP_K,
    description="Jumlah kandidat kelas teratas yang dikembalikan",
  ),
) -> PredictionResponse:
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

  predictor = _get_predictor(request)

  try:
    top_preds = predictor.predict(image_bytes=image_bytes, top_k=top_k)
  except ValueError as exc:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail=str(exc),
    ) from exc

  best = top_preds[0]
  return PredictionResponse(
    filename=file.filename or "uploaded_image",
    predicted_class=str(best["class_name"]),
    confidence=float(best["probability"]),
    top_predictions=top_preds,
  )