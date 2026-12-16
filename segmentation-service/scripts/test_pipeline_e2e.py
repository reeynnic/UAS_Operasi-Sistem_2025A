import argparse
import base64
from collections import Counter
from pathlib import Path

import cv2
import httpx
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
SAMPLES_INPUT_DIR = BASE_DIR / "samples" / "input"
SAMPLES_OUTPUT_DIR = BASE_DIR / "samples" / "debug_output"

SEGMENTATION_URL = "http://127.0.0.1:8001"
CLASSIFICATION_URL = "http://127.0.0.1:8002"
EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def pick_default_image() -> Path:
  images = [p for p in sorted(SAMPLES_INPUT_DIR.iterdir()) if p.suffix.lower() in EXTS]
  if not images:
    raise FileNotFoundError(f"Tidak ada gambar di {SAMPLES_INPUT_DIR}")
  return images[0]


def check_services(client: httpx.Client) -> None:
  for name, url in [
    ("Segmentation Service (:8001)", f"{SEGMENTATION_URL}/health"),
    ("Classification Service (:8002)", f"{CLASSIFICATION_URL}/health"),
  ]:
    try:
      resp = client.get(url, timeout=5.0)
      resp.raise_for_status()
      print(f"[OK] {name} aktif -> {resp.json()}")
    except Exception as exc:
      raise RuntimeError(
        f"[GAGAL] {name} belum bisa dihubungi di {url}. Pastikan uvicorn sudah jalan."
      ) from exc


def draw_predictions_on_image(img_bgr: np.ndarray, results: list[dict]) -> np.ndarray:
  vis = img_bgr.copy()
  font_scale = max(0.45, min(vis.shape[0], vis.shape[1]) / 1300.0)
  thickness = max(1, int(round(font_scale * 2)))

  for item in results:
    b = item["bbox"]
    x, y, w, h = b["x"], b["y"], b["width"], b["height"]
    label = f"#{item['grain_id']} {item['predicted_class']} ({item['confidence'] * 100:.1f}%)"

    cv2.rectangle(vis, (x, y), (x + w, y + h), (0, 230, 118), thickness)
    cv2.putText(
      vis,
      label,
      (max(4, x - 10), max(20, y - 8)),
      cv2.FONT_HERSHEY_SIMPLEX,
      font_scale,
      (0, 255, 255),
      thickness,
      cv2.LINE_AA,
    )
  return vis


def main() -> None:
  parser = argparse.ArgumentParser(description="Uji E2E OpenCV (:8001) -> MobileNetV2 (:8002)")
  parser.add_argument("--image", type=str, default=None, help="Path ke foto sampel beras")
  parser.add_argument("--label", type=str, default=None, help="Klaim varietas pada kemasan, misal: 10_Lal_Aush")
  args = parser.parse_args()

  img_path = Path(args.image) if args.image else pick_default_image()
  image_bytes = img_path.read_bytes()

  with httpx.Client(timeout=30.0) as client:
    check_services(client)

    print(f"\n[1/2] Mengirim '{img_path.name}' ke Segmentation Service...")
    seg_resp = client.post(
      f"{SEGMENTATION_URL}/segment",
      params={"include_crops": True, "include_annotated": False},
      files={"file": (img_path.name, image_bytes, "image/png")},
    )
    seg_resp.raise_for_status()
    seg_data = seg_resp.json()

    total_grains = seg_data["total_grains"]
    print(f"      Terdeteksi {total_grains} butir beras.")
    if total_grains == 0:
      print("      Tidak ada butir untuk diklasifikasikan.")
      return

    print(f"[2/2] Mengirim {total_grains} potongan butir ke Classification Service (MobileNetV2.tflite)...")
    grain_results: list[dict] = []

    for grain in seg_data["grains"]:
      gid = grain["grain_id"]
      crop_bytes = base64.b64decode(grain["crop_base64"])

      pred_resp = client.post(
        f"{CLASSIFICATION_URL}/predict",
        params={"top_k": 3},
        files={"file": (f"grain_{gid:03d}.png", crop_bytes, "image/png")},
      )
      pred_resp.raise_for_status()
      pred_data = pred_resp.json()

      grain_results.append(
        {
          "grain_id": gid,
          "bbox": grain["bbox"],
          "predicted_class": pred_data["predicted_class"],
          "confidence": pred_data["confidence"],
        }
      )
      print(
        f"      Butir #{gid:02d} -> {pred_data['predicted_class']:<20} "
        f"(confidence: {pred_data['confidence'] * 100:.2f}%)"
      )

  # Ringkasan komposisi sampel (cikal bakal Aggregation Service)
  counts = Counter(r["predicted_class"] for r in grain_results)
  print("\n=== RINGKASAN KOMPOSISI SAMPEL ===")
  for variety, cnt in counts.most_common():
    pct = (cnt / total_grains) * 100.0
    print(f"- {variety:<20}: {cnt} butir ({pct:.1f}%)")

  if args.label:
    match_cnt = counts.get(args.label, 0)
    match_pct = (match_cnt / total_grains) * 100.0
    other_pct = 100.0 - match_pct
    print(
      f"\n[Cek Label '{args.label}'] -> "
      f"{match_pct:.1f}% sesuai label ({match_cnt}/{total_grains} butir), "
      f"{other_pct:.1f}% terdeteksi sebagai varietas lain."
    )

  # Simpan bukti gambar hasil deteksi + klasifikasi
  arr = np.frombuffer(image_bytes, dtype=np.uint8)
  orig_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
  if orig_bgr is not None:
    SAMPLES_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = SAMPLES_OUTPUT_DIR / f"{img_path.stem}_e2e_classified.png"
    vis_img = draw_predictions_on_image(orig_bgr, grain_results)
    cv2.imwrite(str(out_file), vis_img)
    print(f"\n[OK] Gambar visualisasi hasil klasifikasi tersimpan di: {out_file}")


if __name__ == "__main__":
  main()