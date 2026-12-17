# OryzAI — Sistem Screening Varietas dan Kualitas Beras Berbasis AI dengan Kontainerisasi dan Orkestrasi Kubernetes

> **Proyek Ujian Akhir Semester (UAS) — Mata Kuliah Sistem Operasi (Gasal 2026/2027)**  
> **Program Studi S1 Kecerdasan Artifisial • Fakultas Matematika dan Ilmu Pengetahuan Alam • Universitas Negeri Surabaya (UNESA)**  
> **Dosen Pengampu:** Harmon Prayogi, M.Sc.

### Anggota Tim Penyusun
| Nama Anggota | NIM | Fokus Tanggung Jawab |
| :--- | :---: | :--- |
| **Gustavolta Khizqi Ismail** | `25032014025` | Model AI (MobileNetV2 TFLite Float16), Segmentasi OpenCV (CIE-LAB & Watershed), & Aplikasi Web |
| **Tsabitha Roihana Yusriah Iman** | `25032014050` | Kontainerisasi Multi-Stage Docker, Docker Hub Registry, & Orkestrasi Kubernetes (Minikube & HPA) |
| **Azzahra Regita Cahyani** | `25032014071` | Pipeline MLOps (MLflow, DVC, Makefile, Prometheus/Grafana) & Eksperimen Resource Management / OS |

---

## 1. Gambaran Umum & Target Pengguna

**OryzAI** adalah aplikasi web *screening* cepat komposisi varietas dan indikasi pengoplosan beras berbasis foto sampel. Pengguna cukup menyebar segenggam beras pada permukaan datar yang kontras, memotretnya, lalu sistem mendeteksi tiap butir beras secara otomatis, mengklasifikasikan varietas tiap butir menggunakan model *deep learning* **MobileNetV2 (TFLite Float16)** yang dijalankan *self-hosted*, serta menghitung persentase kesesuaian terhadap klaim label kemasan:
- **SESUAI** (`>= 90%` sesuai klaim varietas kemasan)
- **INDIKASI CAMPURAN RINGAN** (`75% – 89,9%`)
- **INDIKASI OPLOSAN** (`< 75%`)

**Target Pengguna:**
1. Pedagang atau distributor beras skala kecil–menengah untuk memeriksa kesesuaian mutu beras sebelum/saat bertransaksi.
2. Petugas pengawas pangan (Dinas Perdagangan / Satgas Pangan) untuk *screening* lapangan cepat beserta pencatatan riwayat sidak.

---

## 2. Arsitektur Microservices

![Diagram Arsitektur Sistem OryzAI](./docs/Diagram%20Arsitektur.png)

Sistem dipisah menjadi **empat *microservice* independen** agar setiap komponen dapat dikontainerisasi, diskalakan, dan diukur penggunaan sumber dayanya secara terpisah:

| No | Service | Port | Teknologi Utama | Fungsi Utama |
| :-: | :--- | :-: | :--- | :--- |
| 1 | **`frontend`** (API Gateway & Web UI) | `8000` (`NodePort 30080`) | FastAPI, Uvicorn, `httpx`, HTML/CSS/JS | Antarmuka pengguna, orkestrasi paralel ke 3 service hilir (maks. 8 inferensi konkuren/foto), tampilan hasil & riwayat sidak |
| 2 | **`segmentation-service`** | `8000` (`ClusterIP`) | FastAPI, OpenCV Headless, NumPy | Isolasi latar ruang warna **CIE-LAB**, operasi morfologi, deteksi kontur, & algoritma **watershed** untuk memotong tiap butir menjadi citra `224×224` |
| 3 | **`classification-service`** | `8000` (`ClusterIP` + **HPA**) | FastAPI, `ai-edge-litert`, Pillow, NumPy | Inferensi klasifikasi varietas per butir ke 20 kelas menggunakan model `MobileNetV2.tflite` (Float16) |
| 4 | **`aggregation-service`** | `8000` (`ClusterIP` + **PVC**) | FastAPI, SQLite (WAL Mode) | Menghitung komposisi varietas, mengevaluasi status kemurnian terhadap klaim label, & menyimpan riwayat ke volume persisten (`/code/data/aggregation.db`) |

---

## 3. Struktur Repository (Standar Bagian B.1)

```text
UAS_Operasi-Sistem_2025A/
├── app/                            # Kode sumber keempat microservice produk
│   ├── frontend/                   # API Gateway & Web UI
│   ├── segmentation-service/       # Deteksi & pemotongan butir beras (OpenCV CIE-LAB + watershed)
│   ├── classification-service/     # Service inferensi model MobileNetV2 TFLite Float16
│   └── aggregation-service/        # Agregasi komposisi & penyimpanan riwayat SQLite WAL
├── model/                          # Notebook training, evaluasi, artefak model, & dokumentasi dataset
│   ├── MobileNetV2.ipynb           # Kode pelatihan 2 tahap, evaluasi data uji, & konversi TFLite
│   ├── MobileNetV2.tflite          # Bobot model terkuantisasi Float16 (4,35 MB)
│   ├── class_names.json            # Daftar 20 kelas varietas beras
│   └── dokumentasi_dataset.pdf     # Dokumentasi lengkap dataset Mendeley Data V3 (CC BY 4.0)
├── docker/                         # Multi-stage non-root Dockerfile tiap service & docker-compose
│   ├── frontend/Dockerfile
│   ├── segmentation-service/Dockerfile
│   ├── classification-service/Dockerfile
│   ├── aggregation-service/Dockerfile
│   └── docker-compose.yml
├── k8s/                            # Manifest Kubernetes (Deployment, Service, ConfigMap, Secret, PVC, HPA)
├── mlops/                          # Experiment tracking MLflow, DVC, Prometheus, & dashboard Grafana
├── experiments/                    # Script load test Locust, 3 skenario resource, uji OOM, & data hasil
├── docs/                           # Laporan proyek PDF, diagram arsitektur, & slide presentasi
├── Makefile                        # Otomasi build, push, load Minikube, deploy K8s, & verifikasi
└── LICENSE                         # Lisensi Open Source proyek
```

---

## 4. Dokumentasi Model AI & Hasil Evaluasi Data Uji

- **Arsitektur & Sumber Bobot:** `MobileNetV2` (*pretrained* ImageNet — Lisensi **Apache 2.0**), dipilih karena struktur *inverted residuals* & *linear bottlenecks* yang ringan untuk inferensi CPU di dalam container.
- **Dataset Pelatihan & Pengujian:** [*An Image Dataset of Rice Varieties* (Version 3)](https://data.mendeley.com/datasets/3mn9843tz2/3) — Mendeley Data (`DOI: 10.17632/3mn9843tz2.3`, Lisensi **CC BY 4.0**), berisi **4.730 citra asli** dari **20 varietas beras** (`70%` latih = `3.311` | `15%` validasi = `709` | `15%` uji = `710`, *stratified split* sebelum augmentasi untuk mencegah *data leakage*). Dokumentasi lengkap tersedia di [`model/dokumentasi_dataset.pdf`](./model/dokumentasi_dataset.pdf).
- **Strategi Pelatihan & Optimasi Runtime:** Pelatihan 2 tahap (*feature extraction* `LR 1e-3` dan *fine-tuning* 30 layer terakhir `LR 1e-5`), lalu dikonversi ke **TFLite Float16** dan dijalankan dengan runtime ringan `ai-edge-litert`.

| Metrik Evaluasi (Data Uji: 710 Citra) | Model Keras (`.keras`) | Model Produksi TFLite Float16 (`.tflite`) | Keterangan |
| :--- | :---: | :---: | :--- |
| **Akurasi Validasi (709 citra)** | 87,17% | 86,74% | Selisih kuantisasi `-0,42%` |
| **Akurasi Data Uji (710 citra)** | 86,90% | **87,04%** | **Melampaui target minimum `>= 85%`** |
| **Macro / Weighted F1-Score** | 0,87 / 0,87 | **0,87 / 0,87** | *Test Loss* = `0,4047` |
| **Ukuran Berkas Model** | 21,02 MB | **4,35 MB** | **Lebih kecil 79,3% (`4,8×`)** |

---

## 5. Kontainerisasi Docker & Ukuran Image

Seluruh `Dockerfile` di folder [`docker/`](./docker/) menerapkan **3 prinsip keamanan & efisiensi**:
1. **Multi-Stage Build** (`builder` → `runtime` berbasis `python:3.12-slim` dengan `/opt/venv` terisolasi).
2. **Non-Root User** (`appuser`, `UID 1000`).
3. **Tanpa Secret di Dalam Image** (konfigurasi & token disuntikkan saat runtime melalui *environment variable* / Kubernetes `Secret`).

| Service | Docker Hub Image | Base Image | User Runtime | Disk Usage | Content Size |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `frontend` | [`tapolta/oryzai-frontend`](https://hub.docker.com/r/tapolta/oryzai-frontend) | `python:3.12-slim` | `appuser` (non-root) | 254 MB | 60,2 MB |
| `segmentation-service` | [`tapolta/oryzai-segmentation`](https://hub.docker.com/r/tapolta/oryzai-segmentation) | `python:3.12-slim` | `appuser` (non-root) | 598 MB | 148 MB |
| `classification-service` | [`tapolta/oryzai-classification`](https://hub.docker.com/r/tapolta/oryzai-classification) | `python:3.12-slim` | `appuser` (non-root) | 456 MB | 112 MB |
| `aggregation-service` | [`tapolta/oryzai-aggregation`](https://hub.docker.com/r/tapolta/oryzai-aggregation) | `python:3.12-slim` | `appuser` (non-root) | 223 MB | 53,4 MB |

---

## 6. Cara Menjalankan Sistem

### A. Menjalankan Lokal dengan Docker Compose (+ Stack MLOps Monitoring)

```bash
# Menjalankan 4 microservice OryzAI saja (akses UI di http://localhost:8000)
docker compose -f docker/docker-compose.yml up --build -d

# ATAU menjalankan 4 microservice OryzAI + MLflow + Prometheus + Grafana sekaligus
make compose-up
```
Akses layanan lokal:
- **Web UI OryzAI:** `http://localhost:8000`
- **Status Kesehatan Gateway:** `http://localhost:8000/api/status`
- **MLflow Tracking & Model Registry:** `http://localhost:5000` (jalankan `make mlflow-log` untuk mencatat run & registrasi model `v1`)
- **Prometheus UI:** `http://localhost:9090`
- **Grafana Monitoring Dashboard:** `http://localhost:3000` (*auto-provisioned*)

### B. Build & Deploy ke Cluster Kubernetes (Minikube) Menggunakan `Makefile`

Pastikan `minikube` dan `metrics-server` aktif (`minikube start && minikube addons enable metrics-server`), kemudian jalankan:

```bash
# 1. Build keempat image multi-stage dari root repository
make build

# 2. Muat image ke dalam node Minikube (atau gunakan 'make push' ke Docker Hub)
make minikube-load

# 3. Deploy ConfigMap, Secret, PVC, 4 Deployment/Service, dan HPA
make deploy

# 4. Verifikasi rollout & tampilkan status seluruh objek cluster
make verify
```

Akses aplikasi web di Minikube:
```bash
minikube service frontend --url
# atau gunakan port-forward:
kubectl port-forward svc/frontend 30080:8000
```

### C. Demonstrasi Self-Healing Kubernetes
```bash
# Hapus pod classification-service secara paksa dan amati pembuatan pod baru otomatis
kubectl delete pod -l app=classification-service
kubectl get pods -w
```

---

## 7. Eksperimen Resource Management & Analisis Sistem Operasi

![Grafik Perbandingan Hasil Load Test 3 Skenario](./experiments/results/grafik_perbandingan.png)

Pengujian beban dilakukan menggunakan **Locust** (`12 concurrent users`, `45 detik/skenario`) pada cluster Minikube (`4 vCPU`, `7,8 GiB RAM` WSL2 Ubuntu 24.04). Panduan lengkap tersedia di [`experiments/README.md`](./experiments/README.md).

### Konfigurasi `requests` & `limits` Final Berbasis Profiling
| Nama Service | CPU Request / Limit | Memory Request / Limit | Dasar Penentuan Hasil Profiling |
| :--- | :---: | :---: | :--- |
| `frontend` | `100m` / `500m` | `128Mi` / `256Mi` | Idle `39 MiB`; beban *I/O-bound* (orkestrasi HTTP async & pengiriman aset UI) |
| `segmentation-service` | `250m` / `1000m` | `256Mi` / `512Mi` | Idle `158 MiB`; komputasi OpenCV *bursty* saat memproses foto beresolusi besar |
| `classification-service` | `500m` / `1000m` | `256Mi` / `512Mi` | Puncak RAM `107,5 MiB`; titik optimal *load test* (`1 core`, `45,88 RPS`, p95 `230 ms`) + **HPA (CPU 70%, 1–3 replika)** |
| `aggregation-service` | `100m` / `250m` | `128Mi` / `256Mi` | Idle `39 MiB`; komputasi agregasi JSON & SQLite mode WAL sangat ringan |

### Demonstrasi Konsep Sistem Operasi (`namespaces`, `cgroups` CFS, & `OOM Killer`)
Jalankan perintah berikut untuk mendemonstrasikan isolasi `PID/User/Mount/Net namespaces`, statistik *CPU throttling* (`cpu.stat`), serta pembuktian **OOM Killer (`OOMKilled` — `Exit Code: 137`)**:

```bash
bash experiments/inspect_cgroups_oom.sh
```

---

## 8. Lisensi

Proyek ini didistribusikan di bawah lisensi Open Source sebagaimana tercantum pada berkas [`LICENSE`](./LICENSE). Bobot dasar MobileNetV2 berlisensi **Apache 2.0**, sedangkan dataset *An Image Dataset of Rice Varieties V3* (Islam et al., 2023) berlisensi **CC BY 4.0**.