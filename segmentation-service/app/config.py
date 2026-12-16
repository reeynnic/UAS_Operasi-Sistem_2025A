from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SAMPLES_INPUT_DIR = BASE_DIR / "samples" / "input"
SAMPLES_OUTPUT_DIR = BASE_DIR / "samples" / "debug_output"

CROP_SIZE: tuple[int, int] = (224, 224)
PADDING_RATIO: float = 1.45

MIN_AREA_PX: int = 80
MIN_AREA_RATIO: float = 0.0002
MAX_AREA_RATIO: float = 0.45
BORDER_MARGIN_PX: int = 3

# Jarak warna minimal dari latar di ruang warna CIE-LAB (menjaga beras cokelat/merah/bening tetap utuh)
BG_COLOR_DIFF_MIN: float = 18.0

# Watershed hanya aktif jika kontur punya lekukan/cekungan indikasi butir menempel (solidity < 0.89)
SOLIDITY_SPLIT_THRESHOLD: float = 0.89
WATERSHED_PEAK_RATIO: float = 0.40

ALLOWED_CONTENT_TYPES = {
  "image/jpeg",
  "image/jpg",
  "image/png",
  "image/bmp",
  "image/webp",
}