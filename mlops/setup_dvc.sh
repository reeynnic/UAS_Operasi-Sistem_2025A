#!/usr/bin/env bash
# Script inisialisasi DVC (Data Version Control) untuk versioning dataset & artefak model OryzAI
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

if ! command -v dvc >/dev/null 2>&1; then
  echo "[ERROR] Paket 'dvc' belum terpasang. Jalankan: pip install dvc"
  exit 1
fi

if [ ! -d ".dvc" ]; then
  echo "[INFO] Menginisialisasi DVC di repository..."
  dvc init
fi

# Konfigurasi local remote storage DVC agar dvc push / dvc pull dapat didemokan secara lokal
DVC_STORE="/tmp/oryzai-dvc-remote"
mkdir -p "$DVC_STORE"
dvc remote add -d -f localstore "$DVC_STORE"

# Lacak sampel data uji & artefak model dengan DVC
echo "[INFO] Melacak sampel data uji & artefak model menggunakan DVC..."
dvc add app/segmentation-service/samples/input
dvc add model/MobileNetV2.tflite

dvc push
echo "[OK] Versioning data & model DVC selesai! Cek file *.dvc dan jalankan 'dvc status'."
