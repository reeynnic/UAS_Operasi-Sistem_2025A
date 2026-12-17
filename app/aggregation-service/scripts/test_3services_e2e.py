import argparse
import base64
from pathlib import Path

import httpx

BASE_DIR = Path(__file__).resolve().parent.parent
SEG_SAMPLES_DIR = BASE_DIR.parent / "segmentation-service" / "samples" / "input"

SEGMENTATION_URL = "http://127.0.0.1:8001"
CLASSIFICATION_URL = "http://127.0.0.1:8002"
AGGREGATION_URL = "http://127.0.0.1:8003"
EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def pick_default_image() -> Path:
  if not SEG_SAMPLES_DIR.exists():
    raise FileNotFoundError(
      f"Folder sampel tidak ditemukan di {SEG_SAMPLES_DIR}. Gunakan argumen --image."
    )
  images = [p for p in sorted(SEG_SAMPLES_DIR.iterdir()) if p.suffix.lower() in EXTS]
  if not images:
    raise FileNotFoundError(f"Tidak ada file gambar di {SEG_SAMPLES_DIR}")
  return images[0]


def check_all_services(client: httpx.Client) -> None:
  services = [
    ("1. Segmentation (:8001)", f"{SEGMENTATION_URL}/health"),
    ("2. Classification (:8002)", f"{CLASSIFICATION_URL}/health"),
    ("3. Aggregation (:8003)", f"{AGGREGATION_URL}/health"),
  ]
  for name, url in services:
    resp = client.get(url, timeout=5.0)
    resp.raise_for_status()
    print(f"[OK] {name:<26} -> {resp.json()}")


def main() -> None:
  parser = argparse.ArgumentParser(description="Uji Berantai 3 Service OryzAI")
  parser.add_argument("--image", type=str, default=None, help="Path foto sampel beras")
  parser.add_argument("--label", type=str, default="10_Lal_Aush", help="Klaim varietas di kemasan")
  parser.add_argument(
    "--location",
    type=str,
    default="Pasar Wonokromo - Toko A",
    help="Nama lokasi sidak / pedagang",
  )
  parser.add_argument("--brand", type=str, default="Beras Premium X", help="Nama merek beras")
  args = parser.parse_args()

  img_path = Path(args.image) if args.image else pick_default_image()
  img_bytes = img_path.read_bytes()

  with httpx.Client(timeout=30.0) as client:
    check_all_services(client)

    # Tahap 1: Segmentasi OpenCV
    print(f"\n[Tahap 1/3] Mengirim '{img_path.name}' ke Segmentation Service (:8001)...")
    seg_resp = client.post(
      f"{SEGMENTATION_URL}/segment",
      params={"include_crops": True, "include_annotated": False},
      files={"file": (img_path.name, img_bytes, "image/png")},
    )
    seg_resp.raise_for_status()
    grains = seg_resp.json()["grains"]
    print(f"            Terdeteksi {len(grains)} butir.")
    if not grains:
      return

    # Tahap 2: Klasifikasi MobileNetV2.tflite per butir
    print(f"[Tahap 2/3] Mengklasifikasikan {len(grains)} butir ke Classification Service (:8002)...")
    predictions: list[dict[str, int | str | float]] = []
    for g in grains:
      gid = int(g["grain_id"])
      crop_bytes = base64.b64decode(g["crop_base64"])
      pred_resp = client.post(
        f"{CLASSIFICATION_URL}/predict",
        params={"top_k": 3},
        files={"file": (f"grain_{gid:03d}.png", crop_bytes, "image/png")},
      )
      pred_resp.raise_for_status()
      p = pred_resp.json()
      predictions.append(
        {
          "grain_id": gid,
          "predicted_class": p["predicted_class"],
          "confidence": p["confidence"],
        }
      )

    # Tahap 3: Agregasi Komposisi & Simpan Riwayat ke SQLite
    print("[Tahap 3/3] Mengirim hasil prediksi ke Aggregation Service (:8003)...")
    agg_payload = {
      "filename": img_path.name,
      "claimed_label": args.label,
      "location_name": args.location,
      "brand_name": args.brand,
      "save_history": True,
      "predictions": predictions,
    }
    agg_resp = client.post(f"{AGGREGATION_URL}/aggregate", json=agg_payload)
    agg_resp.raise_for_status()
    report = agg_resp.json()

    print("\n================ LAPORAN AKHIR ORYZAI ================")
    print(f"ID Laporan       : #{report['report_id']} ({report['created_at']})")
    print(f"Lokasi / Merek   : {report['location_name']} | {report['brand_name']}")
    print(f"Total Butir      : {report['total_grains']} (Rata-rata confidence: {report['mean_confidence'] * 100:.1f}%)")
    print(f"Status Screening : {report['screening_status']}")
    print(f"Kesimpulan       : {report['summary_text']}")
    print("Rincian Komposisi:")
    for comp in report["composition"]:
      print(
        f"  - {comp['variety']:<20}: {comp['count']} butir "
        f"({comp['percentage']:.1f}% | avg conf {comp['mean_confidence'] * 100:.1f}%)"
      )

    # Cek fitur pantauan tren riwayat per lokasi
    hist_resp = client.get(
      f"{AGGREGATION_URL}/reports",
      params={"location_name": args.location, "limit": 5},
    )
    hist_resp.raise_for_status()
    hist = hist_resp.json()
    print(
      f"\n[Pantauan Riwayat '{args.location}'] -> "
      f"Tercatat {hist['total_records']} pemeriksaan | "
      f"Rata-rata kecocokan label: {hist['avg_match_percentage']}% | "
      f"Temuan indikasi oplosan: {hist['oplosan_indication_count']}x"
    )


if __name__ == "__main__":
  main()