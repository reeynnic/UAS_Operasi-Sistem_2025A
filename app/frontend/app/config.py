import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
STATIC_DIR = WEB_DIR / "static"
INDEX_HTML_PATH = WEB_DIR / "index.html"

SEGMENTATION_URL = os.getenv("SEGMENTATION_URL", "http://127.0.0.1:8001").rstrip("/")
CLASSIFICATION_URL = os.getenv("CLASSIFICATION_URL", "http://127.0.0.1:8002").rstrip("/")
AGGREGATION_URL = os.getenv("AGGREGATION_URL", "http://127.0.0.1:8003").rstrip("/")

# Batas paralelisme request klasifikasi per foto (agar cepat tapi tidak membanjiri RAM)
MAX_CONCURRENT_PREDICTIONS: int = int(os.getenv("MAX_CONCURRENT_PREDICTIONS", "8"))
HTTP_TIMEOUT_SECONDS: float = float(os.getenv("HTTP_TIMEOUT_SECONDS", "45.0"))

ALLOWED_CONTENT_TYPES = {
  "image/jpeg",
  "image/jpg",
  "image/png",
  "image/bmp",
  "image/webp",
}

# Daftar resmi 20 varietas sesuai class_names.json pada MobileNetV2.tflite
RICE_VARIETIES: list[str] = [
  "1_Subol_Lota",
  "2_Bashmoti",
  "3_Ganjiya",
  "4_Shampakatari",
  "5_Katarivog",
  "6_BR28",
  "7_BR29",
  "8_Paijam",
  "9_Bashful",
  "10_Lal_Aush",
  "11_Jirashail",
  "12_Gutisharna",
  "13_Red_Cargo",
  "14_Najirshail",
  "15_Katari_Polao",
  "16_Lal_Biroi",
  "17_Chinigura_Polao",
  "18_Amon",
  "19_Shorna5",
  "20_Lal_Binni",
]