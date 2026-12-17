from dataclasses import dataclass

import cv2
import numpy as np

from app.config import (
  BG_COLOR_DIFF_MIN,
  BORDER_MARGIN_PX,
  MAX_AREA_RATIO,
  MIN_AREA_PX,
  MIN_AREA_RATIO,
  SOLIDITY_SPLIT_THRESHOLD,
  WATERSHED_PEAK_RATIO,
)


@dataclass
class DetectedGrain:
  grain_id: int
  bbox: tuple[int, int, int, int]  # (x, y, w, h)
  area_px: float
  contour: np.ndarray


class RiceSegmenter:
  def __init__(
    self,
    min_area_px: int = MIN_AREA_PX,
    min_area_ratio: float = MIN_AREA_RATIO,
    max_area_ratio: float = MAX_AREA_RATIO,
    border_margin_px: int = BORDER_MARGIN_PX,
    bg_color_diff_min: float = BG_COLOR_DIFF_MIN,
    solidity_split_threshold: float = SOLIDITY_SPLIT_THRESHOLD,
    watershed_peak_ratio: float = WATERSHED_PEAK_RATIO,
  ) -> None:
    self.min_area_px = min_area_px
    self.min_area_ratio = min_area_ratio
    self.max_area_ratio = max_area_ratio
    self.border_margin_px = border_margin_px
    self.bg_color_diff_min = bg_color_diff_min
    self.solidity_split_threshold = solidity_split_threshold
    self.watershed_peak_ratio = watershed_peak_ratio

  def decode_image(self, image_bytes: bytes) -> np.ndarray:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img_bgr is None:
      raise ValueError("File bukan gambar yang valid atau rusak.")
    return img_bgr

  def _build_binary_mask(self, img_bgr: np.ndarray, max_hole_area: int) -> np.ndarray:
    img_h, img_w = img_bgr.shape[:2]
    blurred = cv2.GaussianBlur(img_bgr, (5, 5), 0)

    # Hitung jarak warna CIE-LAB tiap piksel terhadap warna latar dominan
    lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg_lab = np.median(lab.reshape(-1, 3), axis=0)
    color_diff = np.linalg.norm(lab - bg_lab, axis=2)

    median_diff = float(np.median(color_diff))
    bg_sample = color_diff[color_diff <= median_diff + 5.0]
    bg_noise_std = float(np.std(bg_sample)) if bg_sample.size > 0 else 2.0

    thresh_val = max(self.bg_color_diff_min, median_diff + max(14.0, 4.5 * bg_noise_std))
    mask = np.where(color_diff >= thresh_val, 255, 0).astype(np.uint8)

    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k3, iterations=1)

    # Hapus bingkai tepi foto / tepi meja / beras terpotong pinggir kamera lebih dulu
    num_fg, fg_lbls, fg_stats, _ = cv2.connectedComponentsWithStats(mask)
    m = self.border_margin_px
    for i in range(1, num_fg):
      x, y, w, h, _ = fg_stats[i]
      if x <= m or y <= m or (x + w) >= (img_w - m) or (y + h) >= (img_h - m):
        mask[fg_lbls == i] = 0

    k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k5, iterations=1)

    # Tutup lubang tekstur kecil di dalam butir agar utuh
    inv = cv2.bitwise_not(mask)
    num_bg, bg_lbls, bg_stats, _ = cv2.connectedComponentsWithStats(inv)
    for i in range(1, num_bg):
      x, y, w, h, area = bg_stats[i]
      touches_border = x == 0 or y == 0 or (x + w) >= img_w or (y + h) >= img_h
      if not touches_border and area <= max_hole_area:
        mask[bg_lbls == i] = 255

    return mask

  def _split_blob(
    self,
    full_mask: np.ndarray,
    contour: np.ndarray,
    bbox: tuple[int, int, int, int],
    min_area: float,
  ) -> list[np.ndarray]:
    img_h, img_w = full_mask.shape[:2]
    x, y, w, h = bbox
    pad = 6
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(img_w, x + w + pad), min(img_h, y + h + pad)

    poly_mask = np.zeros((y1 - y0, x1 - x0), dtype=np.uint8)
    shifted = contour - np.array([[[x0, y0]]], dtype=contour.dtype)
    cv2.drawContours(poly_mask, [shifted], -1, 255, cv2.FILLED)
    blob_mask = cv2.bitwise_and(full_mask[y0:y1, x0:x1], poly_mask)

    dist = cv2.distanceTransform(blob_mask, cv2.DIST_L2, 5)
    dist_smooth = cv2.GaussianBlur(dist, (7, 7), 0)
    local_max = float(dist_smooth.max())
    if local_max <= 0:
      return [contour]

    nms_r = max(4, int(round(local_max * 0.55)))
    k_nms = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * nms_r + 1, 2 * nms_r + 1))
    dilated = cv2.dilate(dist_smooth, k_nms)
    peaks = np.where(
      (dist_smooth == dilated) & (dist_smooth >= self.watershed_peak_ratio * local_max),
      255,
      0,
    ).astype(np.uint8)

    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    peaks = cv2.dilate(peaks, k3, iterations=2)

    num_seeds, markers = cv2.connectedComponents(peaks)
    if num_seeds <= 2:
      return [contour]

    sure_bg = cv2.dilate(blob_mask, k3, iterations=1)
    unknown = cv2.subtract(sure_bg, peaks)
    markers = markers + 1
    markers[unknown == 255] = 0

    dist_norm = np.clip(255.0 - (dist_smooth / local_max) * 255.0, 0, 255).astype(np.uint8)
    dist_guide = cv2.cvtColor(dist_norm, cv2.COLOR_GRAY2BGR)
    ws = cv2.watershed(dist_guide, markers)

    offset = np.array([[[x0, y0]]], dtype=contour.dtype)
    sub_contours: list[np.ndarray] = []
    for lbl in np.unique(ws):
      if lbl <= 1:
        continue
      sub_mask = np.where((ws == lbl) & (blob_mask > 0), 255, 0).astype(np.uint8)
      found, _ = cv2.findContours(sub_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
      if not found:
        continue
      best_c = max(found, key=cv2.contourArea)
      if float(cv2.contourArea(best_c)) >= min_area:
        sub_contours.append(best_c + offset)

    return sub_contours if sub_contours else [contour]

  def detect(self, img_bgr: np.ndarray) -> tuple[list[DetectedGrain], np.ndarray]:
    img_h, img_w = img_bgr.shape[:2]
    img_area = float(img_h * img_w)
    min_area = max(float(self.min_area_px), img_area * self.min_area_ratio)
    max_area = img_area * self.max_area_ratio
    m = self.border_margin_px

    binary_mask = self._build_binary_mask(img_bgr, max_hole_area=int(min_area * 2.0))
    raw_contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    valid_blobs: list[tuple[np.ndarray, float, float, tuple[int, int, int, int]]] = []
    single_areas: list[float] = []

    for cnt in raw_contours:
      area = float(cv2.contourArea(cnt))
      if area < min_area or area > max_area:
        continue
      x, y, w, h = cv2.boundingRect(cnt)
      if x <= m or y <= m or (x + w) >= (img_w - m) or (y + h) >= (img_h - m):
        continue

      hull_area = float(cv2.contourArea(cv2.convexHull(cnt)))
      solidity = area / hull_area if hull_area > 0 else 1.0
      valid_blobs.append((cnt, area, solidity, (x, y, w, h)))
      if solidity >= self.solidity_split_threshold:
        single_areas.append(area)

    median_single_area = float(np.median(single_areas)) if single_areas else 0.0

    final_contours: list[np.ndarray] = []
    for cnt, area, solidity, bbox in valid_blobs:
      needs_split = (solidity < self.solidity_split_threshold) or (
        median_single_area > 0 and area > 1.65 * median_single_area
      )
      if needs_split:
        final_contours.extend(self._split_blob(binary_mask, cnt, bbox, min_area))
      else:
        final_contours.append(cnt)

    candidates: list[tuple[tuple[int, int, int, int], float, np.ndarray]] = []
    
    for c in final_contours:
      x, y, w, h = cv2.boundingRect(c)
      candidates.append(((int(x), int(y), int(w), int(h)), float(cv2.contourArea(c)), c))

    row_height = max(40, int(np.median([b[3] for b, _, _ in candidates]))) if candidates else 40
    candidates.sort(key=lambda item: (item[0][1] // row_height, item[0][0]))

    detected = [
      DetectedGrain(grain_id=idx, bbox=bbox, area_px=round(area, 1), contour=contour)
      for idx, (bbox, area, contour) in enumerate(candidates, start=1)
    ]
    return detected, binary_mask