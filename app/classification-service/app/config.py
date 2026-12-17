from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"

MODEL_PATH = MODELS_DIR / "MobileNetV2.tflite"
CLASS_NAMES_PATH = MODELS_DIR / "class_names.json"

IMG_SIZE = (224, 224)
DEFAULT_TOP_K = 3
MAX_TOP_K = 20

ALLOWED_CONTENT_TYPES = {
  "image/jpeg",
  "image/jpg",
  "image/png",
  "image/bmp",
  "image/webp",
}