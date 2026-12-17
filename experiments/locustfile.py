"""
Locust Load Testing Script - Proyek OryzAI (UAS Sistem Operasi).

Menguji pengaruh konfigurasi requests & limits (CPU dan Memori) terhadap
Throughput (RPS), Latency (p50, p95, p99), dan Error Rate.

Mode Pengujian (atur lewat environment variable TARGET_MODE):
  1. TARGET_MODE=classification (DEFAULT - sesuai Bab 4.2 Laporan):
     Menembak langsung endpoint POST /predict pada classification-service.
     Contoh (12 concurrent users, 45 detik):
       locust -f experiments/locustfile.py --headless -u 12 -r 4 -t 45s \
         --host http://127.0.0.1:8002 --csv experiments/results/run_s1

  2. TARGET_MODE=gateway (End-to-End 4 Microservices via API Gateway):
     Menembak endpoint POST /api/analyze pada frontend (NodePort 30080 / port 8000).
     Contoh:
       TARGET_MODE=gateway locust -f experiments/locustfile.py --headless -u 6 -r 2 -t 45s \
         --host http://127.0.0.1:30080
"""

from __future__ import annotations

import io
import os
from pathlib import Path

from locust import HttpUser, between, task
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
TARGET_MODE = os.getenv("TARGET_MODE", "classification").strip().lower()


def _load_sample_image_bytes() -> bytes:
    """Muat citra beras sampel ke memori sekali saja agar tidak membebani disk I/O klien."""
    candidates = [
        REPO_ROOT / "app" / "classification-service" / "models" / "Beras1.png",
        REPO_ROOT / "app" / "segmentation-service" / "samples" / "input" / "Beras1.png",
    ]
    for path in candidates:
        if path.exists():
            return path.read_bytes()

    # Fallback: buat citra sintetis 224x224 berlatar hitam dengan elips butir putih
    img = Image.new("RGB", (224, 224), color=(10, 10, 10))
    for y in range(70, 154):
        for x in range(92, 132):
            img.putpixel((x, y), (235, 230, 215))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


SAMPLE_IMAGE_BYTES = _load_sample_image_bytes()


class OryzAILoadUser(HttpUser):
    # Jeda sangat singkat antar-request untuk mensimulasikan beban konkuren konstan (12 user)
    wait_time = between(0.01, 0.05)

    @task
    def send_inference_request(self) -> None:
        if TARGET_MODE == "gateway":
            files = {"file": ("Beras1.png", SAMPLE_IMAGE_BYTES, "image/png")}
            data = {
                "claimed_label": "7_BR29",
                "location_name": "LoadTest-Minikube",
                "brand_name": "Sampel-Uji",
                "save_history": "false",
            }
            with self.client.post(
                "/api/analyze",
                files=files,
                data=data,
                name="POST /api/analyze (Gateway E2E)",
                catch_response=True,
            ) as resp:
                if resp.status_code != 200:
                    resp.failure(f"HTTP {resp.status_code}: {resp.text[:120]}")
                else:
                    resp.success()
        else:
            files = {"file": ("grain_crop_224.png", SAMPLE_IMAGE_BYTES, "image/png")}
            with self.client.post(
                "/predict?top_k=3",
                files=files,
                name="POST /predict (Classification TFLite)",
                catch_response=True,
            ) as resp:
                if resp.status_code != 200:
                    resp.failure(f"HTTP {resp.status_code}: {resp.text[:120]}")
                elif "predicted_class" not in resp.text:
                    resp.failure("Payload prediksi tidak valid")
                else:
                    resp.success()
