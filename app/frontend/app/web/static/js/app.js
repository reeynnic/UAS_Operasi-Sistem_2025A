const STATUS_LABELS = {
  SESUAI: "Sesuai Label Kemasan",
  INDIKASI_CAMPURAN_RINGAN: "Indikasi Campuran Ringan",
  INDIKASI_OPLOSAN: "Indikasi Kuat Oplosan",
  TANPA_KLAIM_LABEL: "Analisis Komposisi Sampel",
};

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatVariety(raw) {
  if (!raw) return "-";
  return raw.replace(/^\d+_/, "").replace(/_/g, " ");
}

async function loadClusterStatus() {
  const dot = document.getElementById("cluster-dot");
  const text = document.getElementById("cluster-text");
  try {
    const res = await fetch("/api/status");
    const data = await res.json();
    const onlineCount = data.services.filter((s) => s.online).length;
    if (data.all_services_online) {
      dot.className = "status-dot online";
      text.textContent = `3/3 Service Aktif`;
    } else {
      dot.className = "status-dot offline";
      text.textContent = `${onlineCount}/3 Service Aktif`;
    }
  } catch {
    dot.className = "status-dot offline";
    text.textContent = "Gateway Terputus";
  }
}

async function loadVarieties() {
  const select = document.getElementById("claimed-label");
  try {
    const res = await fetch("/api/varieties");
    if (!res.ok) return;
    const varieties = await res.json();
    varieties.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v;
      opt.textContent = `${formatVariety(v)} (${v})`;
      select.appendChild(opt);
    });
  } catch {
    // Abaikan jika gagal memuat daftar referensi
  }
}

function setupTabs() {
  const buttons = document.querySelectorAll(".tab-btn");
  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      buttons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");

      const target = btn.dataset.tab;
      document.getElementById("panel-analyze").classList.toggle("hidden", target !== "analyze");
      document.getElementById("panel-history").classList.toggle("hidden", target !== "history");

      if (target === "history") {
        loadHistory();
      }
    });
  });
}

function setupPhotoPreview() {
  const input = document.getElementById("photo-input");
  const preview = document.getElementById("photo-preview");
  const placeholder = document.getElementById("dropzone-placeholder");

  input.addEventListener("change", () => {
    const file = input.files && input.files[0];
    if (!file) return;
    preview.src = URL.createObjectURL(file);
    preview.classList.remove("hidden");
    placeholder.classList.add("hidden");
  });
}

function renderAnalysisResult(data) {
  document.getElementById("result-empty").classList.add("hidden");
  const content = document.getElementById("result-content");
  content.classList.remove("hidden");

  const badge = document.getElementById("verdict-badge");
  const meta = document.getElementById("verdict-meta");
  const summary = document.getElementById("verdict-summary");

  if (data.total_grains === 0 || !data.report) {
    badge.className = "status-badge badge-TANPA_KLAIM_LABEL";
    badge.textContent = "Tidak Ada Butir Terdeteksi";
    meta.textContent = `${data.elapsed_ms} ms`;
    summary.textContent = data.message || "Tidak ada butir beras yang valid ditemukan.";
    document.getElementById("metric-grains").textContent = "0";
    document.getElementById("metric-dominant").textContent = "-";
    document.getElementById("metric-confidence").textContent = "0%";
    document.getElementById("composition-list").innerHTML = "";
    document.getElementById("grains-grid").innerHTML = "";
    return;
  }

  const report = data.report;
  const st = report.screening_status;
  badge.className = `status-badge badge-${st}`;
  badge.textContent = STATUS_LABELS[st] || st;
  meta.textContent = `${ (data.elapsed_ms / 1000).toFixed(2) } detik${report.report_id ? ` • Laporan #${report.report_id}` : ""}`;
  summary.textContent = report.summary_text;

  document.getElementById("metric-grains").textContent = `${report.total_grains} butir`;
  document.getElementById("metric-dominant").textContent = `${formatVariety(report.dominant_variety)} (${report.dominant_percentage.toFixed(1)}%)`;
  document.getElementById("metric-confidence").textContent = `${(report.mean_confidence * 100).toFixed(1)}%`;

  // Bar komposisi
  const compHtml = report.composition
    .map(
      (c) => `
      <div class="comp-item">
        <div class="comp-item-head">
          <strong>${escapeHtml(formatVariety(c.variety))} <small>(${escapeHtml(c.variety)})</small></strong>
          <span>${c.count} butir • <strong>${c.percentage.toFixed(1)}%</strong></span>
        </div>
        <div class="comp-bar-track">
          <div class="comp-bar-fill" style="width: ${Math.min(100, c.percentage)}%"></div>
        </div>
      </div>`
    )
    .join("");
  document.getElementById("composition-list").innerHTML = compHtml;

  // Gambar anotasi OpenCV
  const annImg = document.getElementById("annotated-image");
  if (data.annotated_image_base64) {
    annImg.src = `data:image/png;base64,${data.annotated_image_base64}`;
  }

  // Potongan tiap butir
  const grainsHtml = data.grains
    .map(
      (g) => `
      <div class="grain-item">
        ${g.crop_base64 ? `<img src="data:image/png;base64,${g.crop_base64}" alt="Butir #${g.grain_id}" />` : ""}
        <div class="grain-id">Butir #${g.grain_id}</div>
        <div class="grain-cls">${escapeHtml(formatVariety(g.predicted_class))}</div>
        <div class="grain-conf">${(g.confidence * 100).toFixed(1)}%</div>
      </div>`
    )
    .join("");
  document.getElementById("grains-grid").innerHTML = grainsHtml;
}

function setupAnalyzeForm() {
  const form = document.getElementById("analyze-form");
  const btn = document.getElementById("submit-analyze");
  const errEl = document.getElementById("form-error");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errEl.classList.add("hidden");

    const fileInput = document.getElementById("photo-input");
    if (!fileInput.files || !fileInput.files[0]) {
      errEl.textContent = "Pilih foto sampel beras terlebih dahulu.";
      errEl.classList.remove("hidden");
      return;
    }

    const fd = new FormData();
    fd.append("file", fileInput.files[0]);
    fd.append("claimed_label", document.getElementById("claimed-label").value);
    fd.append("location_name", document.getElementById("location-name").value);
    fd.append("brand_name", document.getElementById("brand-name").value);
    fd.append("save_history", document.getElementById("save-history").checked ? "true" : "false");

    btn.disabled = true;
    btn.textContent = "Menganalisis Butir Beras...";

    try {
      const res = await fetch("/api/analyze", { method: "POST", body: fd });
      const payload = await res.json();
      if (!res.ok) {
        throw new Error(payload.detail || "Terjadi kesalahan saat menganalisis gambar.");
      }
      renderAnalysisResult(payload);
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    } finally {
      btn.disabled = false;
      btn.textContent = "Analisis Sampel Beras";
    }
  });
}

async function loadHistory() {
  const tbody = document.getElementById("history-tbody");
  const loc = document.getElementById("filter-location").value.trim();
  const st = document.getElementById("filter-status").value;

  const params = new URLSearchParams({ limit: "30" });
  if (loc) params.set("location_name", loc);
  if (st) params.set("screening_status", st);

  try {
    const res = await fetch(`/api/reports?${params.toString()}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Gagal memuat riwayat");

    document.getElementById("hist-total").textContent = data.total_records;
    document.getElementById("hist-avg-match").textContent =
      data.avg_match_percentage !== null ? `${data.avg_match_percentage.toFixed(1)}%` : "-";
    document.getElementById("hist-oplosan").textContent = `${data.oplosan_indication_count} temuan`;

    if (!data.items || data.items.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="table-empty">Belum ada data riwayat yang cocok.</td></tr>`;
      return;
    }

    tbody.innerHTML = data.items
      .map((item) => {
        const dt = new Date(item.created_at).toLocaleString("id-ID", {
          dateStyle: "medium",
          timeStyle: "short",
        });
        const locBrand = [item.location_name, item.brand_name].filter(Boolean).join(" • ") || "-";
        return `
          <tr>
            <td><strong>#${item.report_id}</strong><br/><small>${escapeHtml(dt)}</small></td>
            <td>${escapeHtml(locBrand)}<br/><small>${escapeHtml(item.filename)}</small></td>
            <td>${item.claimed_label ? escapeHtml(formatVariety(item.claimed_label)) : "-"}</td>
            <td>${item.total_grains}</td>
            <td><span class="status-badge badge-${item.screening_status}">${escapeHtml(STATUS_LABELS[item.screening_status] || item.screening_status)}</span></td>
            <td>${escapeHtml(item.summary_text)}</td>
          </tr>`;
      })
      .join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6" class="table-empty">${escapeHtml(err.message)}</td></tr>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  setupTabs();
  setupPhotoPreview();
  setupAnalyzeForm();
  loadClusterStatus();
  loadVarieties();
  document.getElementById("btn-filter-history").addEventListener("click", loadHistory);
});