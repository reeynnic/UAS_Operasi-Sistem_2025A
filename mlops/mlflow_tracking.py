"""
Script Experiment Tracking & Model Registry MLflow untuk Proyek OryzAI.
Mencatat hyperparameter, metrik evaluasi pada 710 citra uji, artefak model TFLite Float16,
serta mendaftarkan versi model ke MLflow Model Registry sesuai Laporan Bab II & Bab IV.

Cara menjalankan:
  1. Jalankan MLflow server (di terminal terpisah atau background):
     mlflow server \
       --backend-store-uri sqlite:///mlops/mlflow.db \
       --default-artifact-root ./mlops/mlruns \
       --host 0.0.0.0 --port 5000

  2. Jalankan script ini dari root repository:
     python3 mlops/mlflow_tracking.py
"""

from __future__ import annotations

import os
from pathlib import Path

import mlflow

REPO_ROOT = Path(__file__).resolve().parent.parent
TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")

EXPERIMENT_NAME = "OryzAI-Rice-Classification"
RUN_NAME = "MobileNetV2-FineTuned-TFLite-FP16"
REGISTERED_MODEL_NAME = "OryzAI-MobileNetV2-TFLite"


def main() -> None:
    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT_NAME)

    params = {
        "model_architecture": "MobileNetV2",
        "pretrained_weights": "ImageNet",
        "input_size": "224x224x3",
        "num_classes": 20,
        "dataset": "Mendeley_Rice_Varieties_V3_4730",
        "split_ratio": "70/15/15_stratified",
        "stage1_lr": 0.001,
        "stage2_lr": 1e-05,
        "fine_tune_unfrozen_layers": 30,
        "export_format": "TFLite_Float16_LiteRT",
    }

    metrics = {
        "val_accuracy_keras": 0.8717,
        "val_accuracy_tflite": 0.8674,
        "test_accuracy_keras": 0.8690,
        "test_accuracy_tflite": 0.8704,
        "test_loss": 0.4047,
        "macro_f1_score": 0.87,
        "keras_model_size_mb": 21.02,
        "tflite_model_size_mb": 4.35,
        "size_reduction_pct": 79.3,
    }

    with mlflow.start_run(run_name=RUN_NAME) as run:
        mlflow.set_tags(
            {
                "project": "OryzAI",
                "course": "UAS Sistem Operasi 2026/2027",
                "dataset_doi": "10.17632/3mn9843tz2.3",
                "runtime": "ai-edge-litert",
            }
        )

        mlflow.log_params(params)
        mlflow.log_metrics(metrics)

        # Catat artefak model & daftar kelas yang berada di repository
        candidates = [
            REPO_ROOT / "app" / "classification-service" / "models" / "MobileNetV2.tflite",
            REPO_ROOT / "app" / "classification-service" / "models" / "class_names.json",
            REPO_ROOT / "model" / "dokumentasi_dataset.pdf",
        ]
        for artifact in candidates:
            if artifact.exists():
                mlflow.log_artifact(str(artifact), artifact_path="model_artifacts")
                print(f"[OK] Artefak tercatat: {artifact.relative_to(REPO_ROOT)}")

        # Daftarkan ke MLflow Model Registry untuk memenuhi syarat Model Versioning
        artifact_uri = f"runs:/{run.info.run_id}/model_artifacts"
        registered = mlflow.register_model(
            model_uri=artifact_uri,
            name=REGISTERED_MODEL_NAME,
        )
        print(f"[OK] Run ID           : {run.info.run_id}")
        print(f"[OK] Registered Model : {registered.name} (versi v{registered.version})")


if __name__ == "__main__":
    main()
