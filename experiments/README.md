# Eksperimen Resource Management & Analisis Konsep Sistem Operasi — OryzAI

Direktori `experiments/` berisi seluruh artefak eksperimen **Manajemen Sumber Daya (Resource Management)** dan pembuktian **Konsep Sistem Operasi** sesuai Bab IV pada Laporan Proyek OryzAI:

1. **Script Load Testing (Locust):** [`locustfile.py`](./locustfile.py)
2. **Script Inspeksi Kernel Linux (`namespaces`, `cgroups`, & `OOM Killer`):** [`inspect_cgroups_oom.sh`](./inspect_cgroups_oom.sh)
3. **Manifest Skenario Resource Kubernetes:** [`scenarios/`](./scenarios/)
   - [`scenario1-0.5cpu-1gi.yaml`](./scenarios/scenario1-0.5cpu-1gi.yaml) — Batas ketat (`500m` CPU / `1Gi` RAM)
   - [`scenario2-1cpu-2gi.yaml`](./scenarios/scenario2-1cpu-2gi.yaml) — Batas menengah/optimal (`1000m` CPU / `2Gi` RAM)
   - [`scenario3-2cpu-4gi.yaml`](./scenarios/scenario3-2cpu-4gi.yaml) — Batas longgar (`2000m` CPU / `4Gi` RAM)
   - [`oom-test-48mi.yaml`](./scenarios/oom-test-48mi.yaml) — Pod uji pembuktian `OOMKilled` (`48Mi` RAM → `Exit Code: 137`)
4. **Data & Grafik Hasil Eksperimen:** [`results/`](./results/)
   - [`summary_3_scenarios.csv`](./results/summary_3_scenarios.csv)
   - [`grafik_perbandingan.png`](./results/grafik_perbandingan.png)

---

## 1. Ringkasan Hasil Pengujian 3 Skenario (Locust: 12 Concurrent Users, 45 Detik)

Lingkungan uji: Cluster **Minikube** lokal (Intel Core i7-9700 @ 3,00 GHz, alokasi 4 vCPU & RAM 7,8 GiB pada WSL2 Ubuntu 24.04).

| Metrik | Skenario 1 (`0,5 CPU / 1 GiB`) | Skenario 2 (`1 CPU / 2 GiB`) | Skenario 3 (`2 CPU / 4 GiB`) |
| :--- | :---: | :---: | :---: |
| **Throughput (RPS)** | 22,83 RPS | **45,88 RPS** | 48,13 RPS |
| **Latensi p50 / p95 / p99 (ms)** | 320 / 720 / 780 ms | **160 / 230 / 250 ms** | 140 / 210 / 240 ms |
| **Error Rate (%)** | 0,00% (`0/1.050`) | 0,00% (`0/2.110`) | 0,00% (`0/2.215`) |
| **CPU Throttling (CFS)** | **98,3%** (`450/458` periode) | **73,8%** (`336/455` periode) | **0,0%** (`0/458` periode) |
| **Puncak Memori & OOM** | 107,5 MiB (`0` OOM) | 66,9 MiB (`0` OOM) | 66,1 MiB (`0` OOM) |

**Temuan Utama Profiling:**
- Peningkatan dari **Skenario 1 ke Skenario 2** memangkas latensi **p95 sebesar 68,1%** (`720 ms` → `230 ms`) dan menggandakan throughput **+101%** (`22,83` → `45,88 RPS`) karena kuota CFS naik dari 50 ms menjadi 100 ms penuh per periode 100 ms.
- Peningkatan dari **Skenario 2 ke Skenario 3** menghilangkan *throttling* (`0,0%`), tetapi hanya menaikkan throughput **+4,9%** karena adanya *thread lock* pada satu *instance* interpreter TFLite. Oleh sebab itu, batas **1 CPU (`1000m`)** dipilih sebagai konfigurasi optimal per replika dan dikombinasikan dengan **HPA (1–3 replika, target CPU 70%)** untuk penskalaan horizontal.

---

## 2. Cara Menjalankan Ulang Load Test (Saat Demo / Uji Langsung)

Pasang Locust terlebih dahulu di lingkungan Python lokal/WSL2 Anda:
```bash
pip install locust pillow
```

### A. Menguji Masing-Masing Skenario Resource (HPA Dimatikan Sementara)
```bash
# 1. Matikan HPA sementara agar jumlah replika tetap 1 selama perbandingan murni
kubectl delete hpa classification-hpa --ignore-not-found=true

# 2. Terapkan salah satu skenario (misal Skenario 1: 0.5 CPU / 1 GiB)
kubectl apply -f experiments/scenarios/scenario1-0.5cpu-1gi.yaml
kubectl rollout status deployment/classification-service

# 3. Buka port-forward ke classification-service di background
kubectl port-forward svc/classification-service 8002:8000 &
PF_PID=$!

# 4. Jalankan Locust headless (12 concurrent users, spawn rate 4/s, durasi 45 detik)
locust -f experiments/locustfile.py --headless -u 12 -r 4 -t 45s \
  --host http://127.0.0.1:8002

# 5. Tutup port-forward sebelum mengganti ke skenario berikutnya
kill $PF_PID
```
*(Ulangi langkah 2–5 untuk `scenario2-1cpu-2gi.yaml` dan `scenario3-2cpu-4gi.yaml`).*

### B. Mengembalikan Konfigurasi Final Produksi & Menguji Auto-Scaling HPA
```bash
# Kembalikan Deployment classification-service ke konfigurasi final berdasarkan hasil profiling
kubectl apply -f k8s/classification.yaml
kubectl apply -f k8s/hpa.yaml

# Pantau kenaikan CPU dan scale-up replika (1 -> 3 pod) secara real-time saat diberi beban Locust
kubectl get hpa classification-hpa -w
```

---

## 3. Cara Mendemokan Konsep Sistem Operasi (`cgroups`, `namespaces`, & `OOM Killer`)

Jalankan script berikut dari root repository saat cluster Minikube aktif:

```bash
bash experiments/inspect_cgroups_oom.sh
```

Script ini secara otomatis akan menampilkan:
1. **Bukti Namespaces & Non-Root User:** Proses `uvicorn` berjalan sebagai **`PID 1`** di dalam PID namespace container dengan identitas `uid=1000(appuser)` (bukan `root`).
2. **Bukti `cgroups` & CFS Bandwidth Control:** Isi `/sys/fs/cgroup/cpu.max`, `memory.max`, serta statistik `nr_periods`, `nr_throttled`, dan `throttled_usec` dari `/sys/fs/cgroup/cpu.stat`.
3. **Bukti OOM Killer Kernel Linux:** Men-deploy Pod `oom-test` dengan `limits.memory: 48Mi` yang langsung dimatikan kernel melalui sinyal `SIGKILL` dengan status **`OOMKilled`** dan **`Exit Code: 137`**.

Untuk membersihkan pod uji OOM setelah selesai demo:
```bash
kubectl delete pod oom-test --ignore-not-found=true
```
