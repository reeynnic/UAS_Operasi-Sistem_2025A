import copy
import json
import pathlib

p = pathlib.Path("mlops/grafana/dashboards/dashboard-oryzai.json")
d = json.loads(p.read_text(encoding="utf-8"))
by_id = {x["id"]: x for x in d["panels"]}

REQ = 'oryzai_http_requests_total{path!="/health"}'
DUR = 'oryzai_http_request_duration_seconds'

def set_panel(pid, expr, title):
  by_id[pid]["targets"][0]["expr"] = expr
  by_id[pid]["title"] = title

set_panel(2,
  '100 * (sum(rate(oryzai_http_requests_total{path!="/health",status=~"5.."}[1m])) or vector(0))'
  f' / clamp_min(sum(rate({REQ}[1m])), 0.0001)',
  "Tingkat Error Aplikasi / Error Rate 5xx (%)")
set_panel(3, f'sum(increase({REQ}[1h])) or vector(0)', "Total Request Aplikasi (1 Jam)")
set_panel(4,
  f'1000 * sum(rate({DUR}_sum{{path!="/health"}}[1m]))'
  f' / clamp_min(sum(rate({DUR}_count{{path!="/health"}}[1m])), 0.0001)',
  "Rata-rata Latency Request (ms)")
set_panel(5,
  f'1000 * histogram_quantile(0.95, sum by (le, service) (rate({DUR}_bucket{{path!="/health"}}[1m])))',
  "Latency p95 per Microservice (ms)")
by_id[5]["targets"][0]["legendFormat"] = "{{service}}"

def stat(pid, title, expr, x, unit="short", decimals=0):
  s = copy.deepcopy(by_id[3])
  s.update(id=pid, title=title, gridPos={"h": 8, "w": 6, "x": x, "y": 14})
  s["targets"] = [{"expr": expr, "refId": "A"}]
  s["fieldConfig"]["defaults"].update(unit=unit, decimals=decimals)
  return s

rate_panel = copy.deepcopy(by_id[5])
rate_panel.update(id=7, title="Request Rate per Microservice (req/s)",
                  gridPos={"h": 8, "w": 12, "x": 0, "y": 14})
rate_panel["targets"] = [{
  "expr": f'sum by (service) (rate({REQ}[1m]))',
  "legendFormat": "{{service}}", "refId": "A"}]
rate_panel["fieldConfig"]["defaults"]["unit"] = "reqps"

avg_grains = stat(8, "Rata-rata Butir Terdeteksi per Foto",
  "sum(oryzai_grains_per_photo_sum) / clamp_min(sum(oryzai_grains_per_photo_count), 1)",
  12, decimals=1)
total_photos = stat(9, "Total Foto Diproses", "sum(oryzai_grains_per_photo_count) or vector(0)", 18)

d["panels"] += [rate_panel, avg_grains, total_photos]
d["version"] += 1
p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
print("Dashboard diperbarui")