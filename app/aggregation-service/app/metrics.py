import time

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter(
  "oryzai_http_requests_total",
  "Total request HTTP per service",
  ["service", "method", "path", "status"],
)
LATENCY = Histogram(
  "oryzai_http_request_duration_seconds",
  "Durasi request HTTP (detik)",
  ["service", "method", "path"],
  buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
)


def setup_metrics(app: FastAPI, service_name: str) -> None:
  @app.middleware("http")
  async def metrics_middleware(request: Request, call_next):
    if request.url.path == "/metrics":
      return await call_next(request)

    start = time.perf_counter()
    status_code = 500
    try:
      response = await call_next(request)
      status_code = response.status_code
      return response
    finally:
      route = request.scope.get("route")
      path = getattr(route, "path", "unmatched")
      elapsed = time.perf_counter() - start
      LATENCY.labels(service_name, request.method, path).observe(elapsed)
      REQUESTS.labels(service_name, request.method, path, str(status_code)).inc()

  @app.get("/metrics", include_in_schema=False)
  def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

GRAINS_PER_PHOTO = Histogram(
  "oryzai_grains_per_photo",
  "Jumlah butir beras terdeteksi per foto",
  buckets=(10, 25, 50, 75, 100, 150, 200, 300, 500, 1000),
)