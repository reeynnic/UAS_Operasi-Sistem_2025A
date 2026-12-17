import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "aggregation.db"

DB_PATH = Path(os.getenv("DB_PATH", str(DEFAULT_DB_PATH)))

# Ambang batas screening kemurnian terhadap klaim label kemasan (dalam persen)
PURITY_COMPLIANT_MIN: float = 90.0   # >= 90% -> SESUAI
PURITY_WARNING_MIN: float = 75.0     # 75% - 89.9% -> INDIKASI_CAMPURAN_RINGAN, < 75% -> INDIKASI_OPLOSAN

# Batas bawah skor keyakinan AI untuk menandai butir yang prediksinya meragukan
LOW_CONFIDENCE_THRESHOLD: float = 0.50

DEFAULT_HISTORY_LIMIT: int = 20
MAX_HISTORY_LIMIT: int = 100