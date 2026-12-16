import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
  sys.path.insert(0, str(ROOT_DIR))

import cv2

from app.config import SAMPLES_INPUT_DIR, SAMPLES_OUTPUT_DIR
from app.services.cropper import crop_grain_to_black_square, draw_annotated_image
from app.services.segmenter import RiceSegmenter

EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def main() -> None:
  SAMPLES_INPUT_DIR.mkdir(parents=True, exist_ok=True)
  images = [p for p in sorted(SAMPLES_INPUT_DIR.iterdir()) if p.suffix.lower() in EXTS]

  if not images:
    print(f"Folder masih kosong: {SAMPLES_INPUT_DIR}")
    print("Taruh minimal 1 foto beras (misal Beras1.png atau foto taburan beras) ke samples/input/ lalu jalankan ulang.")
    return

  segmenter = RiceSegmenter()

  for img_path in images:
    img_bgr = segmenter.decode_image(img_path.read_bytes())
    grains, binary_mask = segmenter.detect(img_bgr)
    annotated = draw_annotated_image(img_bgr, grains)

    out_dir = SAMPLES_OUTPUT_DIR / img_path.stem
    crops_dir = out_dir / "crops"
    crops_dir.mkdir(parents=True, exist_ok=True)

    cv2.imwrite(str(out_dir / "01_binary_mask.png"), binary_mask)
    cv2.imwrite(str(out_dir / "02_annotated.png"), annotated)

    for grain in grains:
      crop_img = crop_grain_to_black_square(img_bgr, grain)
      cv2.imwrite(str(crops_dir / f"grain_{grain.grain_id:03d}.png"), crop_img)

    print(f"[OK] {img_path.name} -> Terdeteksi {len(grains)} butir | Hasil: {out_dir}")


if __name__ == "__main__":
  main()