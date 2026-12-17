#!/usr/bin/env bash
# ==============================================================================
# Script Inspeksi Konsep Sistem Operasi di Kubernetes (Bab 4.4 Laporan OryzAI)
# Membuktikan:
#   1. Isolasi Namespaces (PID 1 lokal, non-root UID 1000 appuser, Hostname/UTS)
#   2. Pembatasan & Akuntansi cgroups v2 (cpu.max, memory.max, cpu.stat throttling)
#   3. Manajemen Memori & OOM Killer (limits.memory 48Mi -> OOMKilled, Exit Code 137)
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

POD_NAME="$(kubectl get pods -l app=classification-service -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true)"
if [ -z "$POD_NAME" ]; then
  echo "[ERROR] Pod classification-service belum berjalan di cluster Kubernetes."
  echo "        Jalankan 'make deploy' terlebih dahulu."
  exit 1
fi

echo "=== 1. INSPEKSI NAMESPACES & CGROUPS ($POD_NAME) ==="
kubectl exec "$POD_NAME" -- sh -c '
  id
  hostname
  echo "PID 1: $(tr "\0" " " < /proc/1/cmdline)"
  if [ -f /sys/fs/cgroup/cpu.max ]; then
    echo "cpu.max    : $(cat /sys/fs/cgroup/cpu.max)"
    echo "memory.max : $(cat /sys/fs/cgroup/memory.max)"
    cat /sys/fs/cgroup/cpu.stat
  elif [ -f /sys/fs/cgroup/cpu/cpu.cfs_quota_us ]; then
    echo "cfs_quota_us  : $(cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us)"
    echo "cfs_period_us : $(cat /sys/fs/cgroup/cpu/cpu.cfs_period_us)"
    echo "memory.limit  : $(cat /sys/fs/cgroup/memory/memory.limit_in_bytes)"
    cat /sys/fs/cgroup/cpu/cpu.stat
  fi
'

echo ""
echo "=== 2. BUKTI OOM KILLED (LIMIT MEMORI 48Mi -> EXIT CODE 137) ==="
kubectl delete pod oom-test --ignore-not-found=true >/dev/null 2>&1 || true
kubectl apply -f "$SCRIPT_DIR/scenarios/oom-test-48mi.yaml" >/dev/null

# Tunggu hingga container dimatikan OOM Killer (~2-4 detik)
for _ in $(seq 1 10); do
  STATUS="$(kubectl get pod oom-test -o jsonpath='{.status.containerStatuses[0].state.terminated.reason}' 2>/dev/null || true)"
  if [ "$STATUS" = "OOMKilled" ]; then
    break
  fi
  sleep 1
done

kubectl get pod oom-test
kubectl describe pod oom-test | grep -A 8 "State:" || true
