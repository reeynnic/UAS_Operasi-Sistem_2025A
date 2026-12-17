# Konfigurasi Pipeline MLOps, Experiment Tracking, & Monitoring — OryzAI

Direktori `mlops/` berisi seluruh konfigurasi untuk memenuhi keempat syarat wajib konsep **MLOps** pada proyek **OryzAI**:

1. **Experiment Tracking & Model Versioning (MLflow):** [`mlflow_tracking.py`](./mlflow_tracking.py)
2. **Data & Artifact Versioning (DVC):** [`dvc.yaml`](./dvc.yaml) dan [`setup_dvc.sh`](./setup_dvc.sh)
3. **Otomasi Deployment Berulang (Makefile):** [`../Makefile`](../Makefile)
4. **Monitoring Produksi (Prometheus, Blackbox Exporter, & Grafana):** [`docker-compose.monitoring.yml`](./docker-compose.monitoring.yml), [`prometheus/`](./prometheus/), dan [`grafana/`](./grafana/)

---

## 1. Menjalankan Stack Aplikasi + MLflow + Monitoring (Docker Compose)

Dari **root repository** (`UAS_Operasi-Sistem_2025A/`), jalankan:

```bash
make compose-up
```
*(atau `docker compose -f docker/docker-compose.yml -f mlops/docker-compose.monitoring.yml up --build -d`)*

Daftar endpoint yang aktif:
- **Aplikasi Web OryzAI (`frontend`):** `http://localhost:8000`
- **MLflow Tracking UI & Model Registry:** `http://localhost:5000`
- **Prometheus Targets & Query UI:** `http://localhost:9090`
- **Grafana Monitoring Dashboard:** `http://localhost:3000` (otomatis terbuka tanpa login, atau `admin` / `admin`)

---

## 2. Mencatat Experiment Tracking & Model Registry ke MLflow

Pastikan container `oryzai-mlflow` sudah berjalan di port `5000`, lalu jalankan:

```bash
pip install mlflow
make mlflow-log
```
*(atau `python3 mlops/mlflow_tracking.py`)*

Script ini mencatat:
- **Experiment:** `OryzAI-Rice-Classification`
- **Run:** `MobileNetV2-FineTuned-TFLite-FP16`
- **10 Hyperparameters:** `MobileNetV2`, `ImageNet`, `224x224x3`, `20` kelas, `Mendeley_Rice_Varieties_V3_4730`, `70/15/15_stratified`, `stage1_lr=0.001`, `stage2_lr=1e-05`, `fine_tune_unfrozen_layers=30`, `TFLite_Float16_LiteRT`
- **9 Evaluation Metrics:** termasuk `test_accuracy_tflite = 0.8704` (87,04%), `macro_f1_score = 0.87`, `test_loss = 0.4047`, dan reduksi ukuran model `79.3%` (`21.02 MB` -> `4.35 MB`)
- **MLflow Model Registry:** Mendaftarkan model `OryzAI-MobileNetV2-TFLite` versi `v1`

---

## 3. Versioning Data & Model Menggunakan DVC

Untuk menginisialisasi DVC dan melacak versi sampel data uji serta artefak model lokal:

```bash
pip install dvc
bash mlops/setup_dvc.sh
dvc status
```

Perintah tersebut akan membuat metadata pointer `.dvc` berisi hash konten MD5 di Git serta menyimpan objek data ke DVC remote storage tanpa membebani repository Git.

---

## 4. Otomasi Build, Push, & Deploy ke Kubernetes (Minikube)

Gunakan `Makefile` di root repository untuk menjalankan alur deployment secara konsisten dan dapat diulang:

```bash
# 1. Build keempat image multi-stage non-root
make build

# 2a. (Opsional) Push keempat image ke Docker Hub (tapolta/oryzai-*)
make push

# 2b. Muat keempat image lokal ke dalam cluster Minikube
make minikube-load

# 3. Deploy ConfigMap, Secret, PVC, 4 Deployment/Service, dan HPA ke Kubernetes
make deploy

# 4. Verifikasi rollout & status seluruh objek Kubernetes
make verify
```

### Monitoring Layanan yang Berjalan di Minikube
Apabila keempat service dijalankan di dalam **Minikube** (bukan Docker Compose), jalankan *port-forward* berikut di terminal terpisah:

```bash
kubectl port-forward svc/frontend 30080:8000 &
kubectl port-forward svc/segmentation-service 8001:8000 &
kubectl port-forward svc/classification-service 8002:8000 &
kubectl port-forward svc/aggregation-service 8003:8000 &
```
Lalu gunakan file konfigurasi `mlops/prometheus/prometheus.k8s.yml` pada Prometheus untuk memantau keempat pod secara langsung dari host.
