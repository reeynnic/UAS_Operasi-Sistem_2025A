import cv2
import numpy as np

from app.config import CROP_SIZE, PADDING_RATIO
from app.services.segmenter import DetectedGrain


def crop_grain_to_black_square(
  img_bgr: np.ndarray,
  grain: DetectedGrain,
  crop_size: tuple[int, int] = CROP_SIZE,
  padding_ratio: float = PADDING_RATIO,
) -> np.ndarray:
  x, y, w, h = grain.bbox
  roi = img_bgr[y : y + h, x : x + w]

  # Buat mask lokal hanya untuk kontur butir ini (butir tetangga otomatis terhapus jadi hitam)
  local_mask = np.zeros((h, w), dtype=np.uint8)
  shifted_contour = grain.contour - np.array([[[x, y]]], dtype=grain.contour.dtype)
  cv2.drawContours(local_mask, [shifted_contour], contourIdx=-1, color=255, thickness=cv2.FILLED)

  isolated_grain = cv2.bitwise_and(roi, roi, mask=local_mask)

  # Tempel tepat di tengah kanvas persegi hitam (#000000) agar rasio bentuk beras terjaga
  side = max(int(round(max(w, h) * padding_ratio)), 1)
  canvas = np.zeros((side, side, 3), dtype=np.uint8)
  y_offset = (side - h) // 2
  x_offset = (side - w) // 2
  canvas[y_offset : y_offset + h, x_offset : x_offset + w] = isolated_grain

  interp = cv2.INTER_AREA if side > crop_size[0] else cv2.INTER_LINEAR
  return cv2.resize(canvas, crop_size, interpolation=interp)


def draw_annotated_image(img_bgr: np.ndarray, grains: list[DetectedGrain]) -> np.ndarray:
  vis = img_bgr.copy()
  font_scale = max(0.45, min(vis.shape[0], vis.shape[1]) / 1400.0)
  thickness = max(1, int(round(font_scale * 2)))

  for grain in grains:
    x, y, w, h = grain.bbox
    cv2.drawContours(vis, [grain.contour], -1, (0, 230, 118), thickness)
    cv2.rectangle(vis, (x, y), (x + w, y + h), (255, 196, 0), max(1, thickness - 1))
    cv2.putText(
      vis,
      f"#{grain.grain_id}",
      (x, max(y - 6, 16)),
      cv2.FONT_HERSHEY_SIMPLEX,
      font_scale,
      (0, 255, 255),
      thickness,
      cv2.LINE_AA,
    )
  return vis


def encode_png_bytes(img_bgr: np.ndarray) -> bytes:
  ok, buf = cv2.imencode(".png", img_bgr)
  if not ok:
    raise ValueError("Gagal mengenkode gambar hasil potongan.")
  return buf.tobytes()