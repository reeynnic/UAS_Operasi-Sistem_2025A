import json
import sqlite3
import threading
from pathlib import Path

from app.schemas import (
  HistoryListResponse,
  LabelCheckResult,
  ReportResponse,
  ReportSummaryItem,
  ScreeningStatus,
  VarietyComposition,
)


class ReportRepository:
  def __init__(self, db_path: Path) -> None:
    self.db_path = db_path
    self._lock = threading.Lock()
    self._init_db()

  def _connect(self) -> sqlite3.Connection:
    self.db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(self.db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn

  def _init_db(self) -> None:
    with self._lock, self._connect() as conn:
      conn.execute("PRAGMA journal_mode=WAL;")
      conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          created_at TEXT NOT NULL,
          filename TEXT NOT NULL,
          location_name TEXT,
          brand_name TEXT,
          claimed_label TEXT,
          total_grains INTEGER NOT NULL,
          dominant_variety TEXT NOT NULL,
          dominant_percentage REAL NOT NULL,
          mean_confidence REAL NOT NULL,
          low_confidence_count INTEGER NOT NULL,
          match_percentage REAL,
          screening_status TEXT NOT NULL,
          summary_text TEXT NOT NULL,
          label_check_json TEXT,
          composition_json TEXT NOT NULL
        );
        """
      )
      conn.commit()

  def check_health(self) -> tuple[bool, int]:
    try:
      with self._connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM reports").fetchone()
        total = int(row["cnt"]) if row else 0
      return True, total
    except sqlite3.Error:
      return False, 0

  def save_report(self, report: ReportResponse) -> ReportResponse:
    claimed_label = report.label_check.claimed_label if report.label_check else None
    match_pct = report.label_check.match_percentage if report.label_check else None
    label_json = (
      json.dumps(report.label_check.model_dump()) if report.label_check else None
    )
    comp_json = json.dumps([c.model_dump() for c in report.composition])

    with self._lock, self._connect() as conn:
      cur = conn.execute(
        """
        INSERT INTO reports (
          created_at, filename, location_name, brand_name, claimed_label,
          total_grains, dominant_variety, dominant_percentage,
          mean_confidence, low_confidence_count, match_percentage,
          screening_status, summary_text, label_check_json, composition_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
          report.created_at,
          report.filename,
          report.location_name,
          report.brand_name,
          claimed_label,
          report.total_grains,
          report.dominant_variety,
          report.dominant_percentage,
          report.mean_confidence,
          report.low_confidence_count,
          match_pct,
          report.screening_status,
          report.summary_text,
          label_json,
          comp_json,
        ),
      )
      conn.commit()
      new_id = int(cur.lastrowid or 0)

    return report.model_copy(update={"report_id": new_id})

  def get_report_by_id(self, report_id: int) -> ReportResponse | None:
    with self._connect() as conn:
      row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()

    if row is None:
      return None

    label_check = (
      LabelCheckResult(**json.loads(row["label_check_json"]))
      if row["label_check_json"]
      else None
    )
    composition = [
      VarietyComposition(**item) for item in json.loads(row["composition_json"])
    ]
    status_val: ScreeningStatus = row["screening_status"]

    return ReportResponse(
      report_id=int(row["id"]),
      created_at=str(row["created_at"]),
      filename=str(row["filename"]),
      location_name=row["location_name"],
      brand_name=row["brand_name"],
      total_grains=int(row["total_grains"]),
      dominant_variety=str(row["dominant_variety"]),
      dominant_percentage=float(row["dominant_percentage"]),
      mean_confidence=float(row["mean_confidence"]),
      low_confidence_count=int(row["low_confidence_count"]),
      screening_status=status_val,
      summary_text=str(row["summary_text"]),
      label_check=label_check,
      composition=composition,
    )

  def list_reports(
    self,
    limit: int = 20,
    location_name: str | None = None,
    screening_status: ScreeningStatus | None = None,
  ) -> HistoryListResponse:
    clauses: list[str] = []
    params: list[str | int] = []

    if location_name and location_name.strip():
      clauses.append("LOWER(location_name) LIKE ?")
      params.append(f"%{location_name.strip().lower()}%")

    if screening_status:
      clauses.append("screening_status = ?")
      params.append(screening_status)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT * FROM reports {where_sql} ORDER BY id DESC LIMIT ?"
    params.append(limit)

    with self._connect() as conn:
      rows = conn.execute(sql, params).fetchall()

    items: list[ReportSummaryItem] = []
    match_values: list[float] = []
    oplosan_count = 0

    for row in rows:
      status_val: ScreeningStatus = row["screening_status"]
      m_pct = float(row["match_percentage"]) if row["match_percentage"] is not None else None
      if m_pct is not None:
        match_values.append(m_pct)
      if status_val == "INDIKASI_OPLOSAN":
        oplosan_count += 1

      items.append(
        ReportSummaryItem(
          report_id=int(row["id"]),
          created_at=str(row["created_at"]),
          filename=str(row["filename"]),
          location_name=row["location_name"],
          brand_name=row["brand_name"],
          claimed_label=row["claimed_label"],
          total_grains=int(row["total_grains"]),
          dominant_variety=str(row["dominant_variety"]),
          dominant_percentage=float(row["dominant_percentage"]),
          match_percentage=m_pct,
          screening_status=status_val,
          summary_text=str(row["summary_text"]),
        )
      )

    avg_match = (
      round(sum(match_values) / len(match_values), 2) if match_values else None
    )

    return HistoryListResponse(
      total_records=len(items),
      avg_match_percentage=avg_match,
      oplosan_indication_count=oplosan_count,
      items=items,
    )