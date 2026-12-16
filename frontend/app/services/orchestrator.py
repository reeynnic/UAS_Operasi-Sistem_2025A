import asyncio
import base64
import time
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.config import (
  AGGREGATION_URL,
  CLASSIFICATION_URL,
  MAX_CONCURRENT_PREDICTIONS,
  SEGMENTATION_URL,
)
from app.schemas import (
  AnalyzeGrainDetail,
  AnalyzeResponse,
  GatewayStatusResponse,
  ServiceHealthItem,
)


class OryzAIOrchestrator:
  def __init__(self, client: httpx.AsyncClient) -> None:
    self.client = client
    self.semaphore = asyncio.Semaphore(MAX_CONCURRENT_PREDICTIONS)

  async def check_downstream_services(self) -> GatewayStatusResponse:
    targets = [
      ("segmentation-service", SEGMENTATION_URL),
      ("classification-service", CLASSIFICATION_URL),
      ("aggregation-service", AGGREGATION_URL),
    ]

    async def _probe(name: str, base_url: str) -> ServiceHealthItem:
      try:
        resp = await self.client.get(f"{base_url}/health", timeout=4.0)
        resp.raise_for_status()
        return ServiceHealthItem(name=name, url=base_url, online=True, detail=resp.json())
      except Exception as exc:
        return ServiceHealthItem(name=name, url=base_url, online=False, detail=str(exc))

    results = list(await asyncio.gather(*(_probe(n, u) for n, u in targets)))
    return GatewayStatusResponse(
      all_services_online=all(item.online for item in results),
      services=results,
    )

  async def _predict_single_grain(self, grain: dict[str, Any]) -> AnalyzeGrainDetail:
    gid = int(grain["grain_id"])
    crop_b64: str = grain["crop_base64"]
    crop_bytes = base64.b64decode(crop_b64)

    async with self.semaphore:
      try:
        resp = await self.client.post(
          f"{CLASSIFICATION_URL}/predict",
          params={"top_k": 3},
          files={"file": (f"grain_{gid:03d}.png", crop_bytes, "image/png")},
        )
        resp.raise_for_status()
      except httpx.HTTPError as exc:
        raise HTTPException(
          status_code=status.HTTP_502_BAD_GATEWAY,
          detail=f"Gagal memanggil Classification Service pada butir #{gid}: {exc}",
        ) from exc

    pred = resp.json()
    return AnalyzeGrainDetail(
      grain_id=gid,
      bbox=grain["bbox"],
      area_px=float(grain["area_px"]),
      predicted_class=str(pred["predicted_class"]),
      confidence=float(pred["confidence"]),
      top_predictions=pred.get("top_predictions", []),
      crop_base64=crop_b64,
    )

  async def analyze_sample(
    self,
    filename: str,
    content_type: str,
    image_bytes: bytes,
    claimed_label: str | None = None,
    location_name: str | None = None,
    brand_name: str | None = None,
    save_history: bool = True,
  ) -> AnalyzeResponse:
    t_start = time.perf_counter()

    # 1. Panggil Segmentation Service (OpenCV)
    try:
      seg_resp = await self.client.post(
        f"{SEGMENTATION_URL}/segment",
        params={"include_crops": True, "include_annotated": True},
        files={"file": (filename, image_bytes, content_type)},
      )
      seg_resp.raise_for_status()
    except httpx.HTTPError as exc:
      raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Gagal menghubungi Segmentation Service ({SEGMENTATION_URL}): {exc}",
      ) from exc

    seg_data = seg_resp.json()
    total_grains = int(seg_data["total_grains"])

    if total_grains == 0:
      elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 1)
      return AnalyzeResponse(
        filename=filename,
        elapsed_ms=elapsed_ms,
        image_width=int(seg_data["image_width"]),
        image_height=int(seg_data["image_height"]),
        total_grains=0,
        message="Tidak ada butir beras utuh yang terdeteksi. Pastikan alas foto kontras dan beras tersebar.",
        annotated_image_base64=seg_data.get("annotated_image_base64"),
        grains=[],
        report=None,
      )

    # 2. Panggil Classification Service (MobileNetV2) secara paralel
    classified_grains = list(
      await asyncio.gather(*(self._predict_single_grain(g) for g in seg_data["grains"]))
    )
    classified_grains.sort(key=lambda g: g.grain_id)

    # 3. Panggil Aggregation & Reporting Service
    agg_payload = {
      "filename": filename,
      "claimed_label": claimed_label.strip() if claimed_label and claimed_label.strip() else None,
      "location_name": location_name.strip() if location_name and location_name.strip() else None,
      "brand_name": brand_name.strip() if brand_name and brand_name.strip() else None,
      "save_history": save_history,
      "predictions": [
        {
          "grain_id": g.grain_id,
          "predicted_class": g.predicted_class,
          "confidence": g.confidence,
        }
        for g in classified_grains
      ],
    }

    try:
      agg_resp = await self.client.post(f"{AGGREGATION_URL}/aggregate", json=agg_payload)
      agg_resp.raise_for_status()
    except httpx.HTTPError as exc:
      raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Gagal menghubungi Aggregation Service ({AGGREGATION_URL}): {exc}",
      ) from exc

    elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 1)
    return AnalyzeResponse(
      filename=filename,
      elapsed_ms=elapsed_ms,
      image_width=int(seg_data["image_width"]),
      image_height=int(seg_data["image_height"]),
      total_grains=total_grains,
      message=None,
      annotated_image_base64=seg_data.get("annotated_image_base64"),
      grains=classified_grains,
      report=agg_resp.json(),
    )

  async def fetch_reports(
    self,
    limit: int = 20,
    location_name: str | None = None,
    screening_status: str | None = None,
  ) -> dict[str, Any]:
    params: dict[str, str | int] = {"limit": limit}
    if location_name and location_name.strip():
      params["location_name"] = location_name.strip()
    if screening_status and screening_status.strip():
      params["screening_status"] = screening_status.strip()

    try:
      resp = await self.client.get(f"{AGGREGATION_URL}/reports", params=params)
      resp.raise_for_status()
      return resp.json()
    except httpx.HTTPError as exc:
      raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Gagal mengambil riwayat dari Aggregation Service: {exc}",
      ) from exc

  async def fetch_report_detail(self, report_id: int) -> dict[str, Any]:
    try:
      resp = await self.client.get(f"{AGGREGATION_URL}/reports/{report_id}")
      if resp.status_code == 404:
        raise HTTPException(status_code=404, detail="Laporan tidak ditemukan.")
      resp.raise_for_status()
      return resp.json()
    except HTTPException:
      raise
    except httpx.HTTPError as exc:
      raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Gagal mengambil detail laporan: {exc}",
      ) from exc