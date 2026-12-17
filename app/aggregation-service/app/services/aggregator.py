from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.config import (
  LOW_CONFIDENCE_THRESHOLD,
  PURITY_COMPLIANT_MIN,
  PURITY_WARNING_MIN,
)
from app.schemas import (
  AggregateRequest,
  LabelCheckResult,
  ReportResponse,
  ScreeningStatus,
  VarietyComposition,
)

WIB_TZ = timezone(timedelta(hours=7))


class RiceAggregator:
  def __init__(
    self,
    compliant_min: float = PURITY_COMPLIANT_MIN,
    warning_min: float = PURITY_WARNING_MIN,
    low_conf_threshold: float = LOW_CONFIDENCE_THRESHOLD,
  ) -> None:
    self.compliant_min = compliant_min
    self.warning_min = warning_min
    self.low_conf_threshold = low_conf_threshold

  def _evaluate_status(self, match_pct: float) -> ScreeningStatus:
    if match_pct >= self.compliant_min:
      return "SESUAI"
    if match_pct >= self.warning_min:
      return "INDIKASI_CAMPURAN_RINGAN"
    return "INDIKASI_OPLOSAN"

  def build_report(self, req: AggregateRequest) -> ReportResponse:
    total_grains = len(req.predictions)
    conf_by_variety: dict[str, list[float]] = defaultdict(list)
    low_conf_count = 0
    total_conf = 0.0

    for item in req.predictions:
      conf_by_variety[item.predicted_class].append(item.confidence)
      total_conf += item.confidence
      if item.confidence < self.low_conf_threshold:
        low_conf_count += 1

    # Urutkan dari jumlah butir terbanyak, lalu rata-rata confidence tertinggi
    sorted_groups = sorted(
      conf_by_variety.items(),
      key=lambda kv: (len(kv[1]), sum(kv[1]) / len(kv[1])),
      reverse=True,
    )

    composition: list[VarietyComposition] = []
    for variety, confs in sorted_groups:
      cnt = len(confs)
      pct = round((cnt / total_grains) * 100.0, 2)
      avg_c = round(sum(confs) / cnt, 4)
      composition.append(
        VarietyComposition(
          variety=variety,
          count=cnt,
          percentage=pct,
          mean_confidence=avg_c,
        )
      )

    dominant = composition[0]
    mean_confidence = round(total_conf / total_grains, 4)
    created_at = datetime.now(WIB_TZ).isoformat(timespec="seconds")

    claimed = req.claimed_label.strip() if req.claimed_label else None
    clean_location = req.location_name.strip() if req.location_name else None
    clean_brand = req.brand_name.strip() if req.brand_name else None

    label_check: LabelCheckResult | None = None
    screening_status: ScreeningStatus = "TANPA_KLAIM_LABEL"
    summary_text = (
      f"Varietas dominan: {dominant.variety} ({dominant.percentage:.1f}%, "
      f"{dominant.count}/{total_grains} butir)."
    )

    if claimed:
      matched_count = len(conf_by_variety.get(claimed, []))
      other_count = total_grains - matched_count
      match_pct = round((matched_count / total_grains) * 100.0, 2)
      other_pct = round(100.0 - match_pct, 2)
      screening_status = self._evaluate_status(match_pct)

      summary_text = (
        f"{match_pct:.1f}% sesuai label {claimed} ({matched_count}/{total_grains} butir), "
        f"{other_pct:.1f}% terdeteksi sebagai varietas lain."
      )
      label_check = LabelCheckResult(
        claimed_label=claimed,
        matched_count=matched_count,
        other_count=other_count,
        match_percentage=match_pct,
        other_percentage=other_pct,
        status=screening_status,
        summary=summary_text,
      )

    return ReportResponse(
      report_id=None,
      created_at=created_at,
      filename=req.filename,
      location_name=clean_location,
      brand_name=clean_brand,
      total_grains=total_grains,
      dominant_variety=dominant.variety,
      dominant_percentage=dominant.percentage,
      mean_confidence=mean_confidence,
      low_confidence_count=low_conf_count,
      screening_status=screening_status,
      summary_text=summary_text,
      label_check=label_check,
      composition=composition,
    )