/* ============================================================================
 * Sondaj Hafızası — 3B CBS Arayüz Kontrolcüsü
 * Canlı modda .NET 8 API + GeoServer WMS'e bağlanır; API kapalıysa kullanıcıyı
 * bilgilendirerek yerleşik önizleme verisiyle arayüzü sergiler.
 * ============================================================================ */

const API_BASE = window.location.protocol === "file:" ? "http://localhost:5050/api" : "/api";
const GEOSERVER_WMS = window.location.protocol === "file:"
  ? "http://localhost:8080/geoserver/sondaj/wms"
  : "/geoserver/sondaj/wms";

const EVENT_LABELS = {
  LOST_CIRCULATION: "Kayıp Sirkülasyon",
  STUCK_PIPE: "Boru Sıkışması",
  WELLBORE_COLLAPSE: "Kuyu Duvarı Göçmesi",
  KICK: "Gaz Gelişi / Kick",
};

const SEVERITY_COLORS = {
  CRITICAL: "#dc2626",
  HIGH: "#ea580c",
  MEDIUM: "#2563eb",
  LOW: "#059669",
};

// API kapalıyken yalnızca arayüz önizlemesi için gömülü sentetik veri
const PREVIEW_DATA = {
  fields: [
    {
      fieldId: 1,
      fieldCode: "GABAR-SYN",
      name: "Gabar Dağlık Kara Sahası (Sentetik TPIC Senaryosu)",
      regionCode: "SIRNAK",
      analysisSrid: 5258,
      centerLon: 42.32,
      centerLat: 37.45,
      description: "Kaynak: ED50 UTM 38N (23038) → TUREF TM42 (5258). RKB 1.180–1.520 m.",
      isSynthetic: true,
    },
  ],
  wells: [
    { wellId: 1, wellName: "GBR-1 (Sentetik)", rigCode: "TP1500-KY1", rkbElevationM: 1245, rawSrid: 23038, analysisSrid: 5258, lon: 42.314, lat: 37.454, totalNptHours: 58.5 },
    { wellId: 2, wellName: "GBR-2 (Sentetik)", rigCode: "TP1500-SO1", rkbElevationM: 1410, rawSrid: 23038, analysisSrid: 5258, lon: 42.326, lat: 37.448, totalNptHours: 72.0 },
    { wellId: 3, wellName: "GBR-3 (Sentetik)", rigCode: "TP1500-NS1", rkbElevationM: 1335, rawSrid: 23038, analysisSrid: 5258, lon: 42.318, lat: 37.443, totalNptHours: 41.5 },
  ],
  plans: [
    {
      planId: 1,
      fieldId: 1,
      fieldCode: "GABAR-SYN",
      planName: "GBR-PLAN-2026-01",
      description: "Mardin Grubu hedefli planlanan kara sondajı (Önizleme Modu).",
      rkbElevationM: 1350,
      analysisSrid: 5258,
      trajectoryGeoJson: JSON.stringify({
        type: "LineString",
        coordinates: [[42.319, 37.451], [42.321, 37.449], [42.324, 37.446]],
      }),
    },
  ],
  riskReport: {
    summary: { riskZoneCount: 3, totalMatchedEvents: 5, totalHistoricalNptHours: 118.5, highestRiskScore: 94.2, topFormation: "Mardin Grubu" },
    zones: [
      { tvdssBinStartM: 1800, tvdssBinEndM: 2000, formationName: "Mardin Grubu", eventType: "LOST_CIRCULATION", offsetWellCount: 3, eventCount: 3, totalNptHours: 68.5, avgNptHours: 22.8, minHorizontalDistM: 410.5, maxSeverity: "CRITICAL", riskScore: 94.2 },
      { tvdssBinStartM: 1400, tvdssBinEndM: 1600, formationName: "Karaboğaz", eventType: "KICK", offsetWellCount: 1, eventCount: 1, totalNptHours: 31.0, avgNptHours: 31.0, minHorizontalDistM: 520.0, maxSeverity: "CRITICAL", riskScore: 56.1 },
      { tvdssBinStartM: 1000, tvdssBinEndM: 1200, formationName: "Garzan", eventType: "WELLBORE_COLLAPSE", offsetWellCount: 1, eventCount: 1, totalNptHours: 19.0, avgNptHours: 19.0, minHorizontalDistM: 615.2, maxSeverity: "HIGH", riskScore: 44.9 },
    ],
  },
  riskEvents: [
    { eventId: 101, wellName: "GBR-1 (Sentetik)", reportDate: "2024-06-12", mdStartM: 3210, tvdssM: 1915, horizontalDistM: 410.5, verticalDiffM: 18.2, iadcCode: "LC", eventType: "LOST_CIRCULATION", severity: "CRITICAL", nptHours: 32.5, formationName: "Mardin Grubu", rawDdrText: "Mardin Grubu karstik dolomitik kireçtaşında ağır çamur kaçağı ve tam kayıp sirkülasyon oluştu. Çift kademeli LCM pompalandı.", lon: 42.316, lat: 37.452 },
    { eventId: 102, wellName: "GBR-2 (Sentetik)", reportDate: "2025-02-19", mdStartM: 3385, tvdssM: 1922, horizontalDistM: 520.0, verticalDiffM: 24.0, iadcCode: "GK", eventType: "KICK", severity: "CRITICAL", nptHours: 31.0, formationName: "Karaboğaz", rawDdrText: "Karaboğaz yüksek basınç zonunda gaz gelişi tespit edildi. BOP kapatıldı ve kuyu kontrolü uygulandı.", lon: 42.325, lat: 37.447 },
  ],
};

const state = {
  liveMode: false,
  fields: [],
  plans: [],
  selectedField: null,
  selectedPlan: null,
  eventMarkers: new Map(),
};

// Leaflet Harita Kurulumu
const map = L.map("map", { zoomControl: true }).setView([37.65, 41.0], 7);
L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
  attribution: "&copy; OpenStreetMap &copy; CARTO",
  maxZoom: 18,
}).addTo(map);

const layerWells = L.layerGroup().addTo(map);
const layerPlan = L.layerGroup().addTo(map);
const layerRiskEvents = L.layerGroup().addTo(map);
const layerWmsHeatmap = L.tileLayer.wms(GEOSERVER_WMS, {
  layers: "sondaj:drilling_events",
  styles: "sondaj:npt_heatmap",
  format: "image/png",
  transparent: true,
  opacity: 0.72,
});

// Yardımcılar
async function apiGet(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function formatEventType(code) {
  return EVENT_LABELS[code] || code;
}

// Başlatma
async function init() {
  bindUIEvents();

  try {
    const health = await apiGet("/health");
    state.liveMode = true;
    const badge = document.getElementById("statusBadge");
    badge.className = "status-pill status-online";
    badge.textContent = `Canlı · ${health.wellCount} kuyu · ${health.eventCount} olay`;

    state.fields = await apiGet("/fields");
    await loadAuditPanels();
  } catch (err) {
    state.liveMode = false;
    const badge = document.getElementById("statusBadge");
    badge.className = "status-pill status-preview";
    badge.textContent = "Önizleme Modu (API kapalı — make up && make etl)";
    state.fields = PREVIEW_DATA.fields;
    renderAuditFallback();
  }

  renderFieldDropdown();
  if (state.fields.length > 0) {
    await onFieldChanged(state.fields[0].fieldId);
  }
}

function renderFieldDropdown() {
  const sel = document.getElementById("fieldSelect");
  sel.innerHTML = state.fields
    .map((f) => `<option value="${f.fieldId}">${escapeHtml(f.name)}</option>`)
    .join("");
}

async function onFieldChanged(fieldId) {
  const field = state.fields.find((f) => f.fieldId === Number(fieldId));
  if (!field) return;
  state.selectedField = field;

  document.getElementById("lblSrid").textContent = `EPSG:${field.analysisSrid}`;
  document.getElementById("lblRegion").textContent = field.regionCode;
  document.getElementById("fieldDesc").textContent = field.description || "";

  const tag = document.getElementById("fieldDataBadge");
  tag.textContent = field.isSynthetic ? "SENTETİK TEST" : "AÇIK VERİ";
  tag.className = `tag ${field.isSynthetic ? "tag-synthetic" : "tag-real"}`;

  // Modal için varsayılan koordinatları güncelle
  document.getElementById("inpLon").value = field.centerLon.toFixed(4);
  document.getElementById("inpLat").value = field.centerLat.toFixed(4);

  const wells = state.liveMode
    ? await apiGet(`/fields/${field.fieldId}/wells`)
    : PREVIEW_DATA.wells;
  renderWellsOnMap(wells);

  state.plans = state.liveMode
    ? await apiGet(`/plans?fieldId=${field.fieldId}`)
    : PREVIEW_DATA.plans;
  renderPlanDropdown();

  map.setView([field.centerLat, field.centerLon], 13);

  if (state.plans.length > 0) {
    await onPlanChanged(state.plans[0].planId);
  } else {
    layerPlan.clearLayers();
    layerRiskEvents.clearLayers();
    document.getElementById("riskZonesContainer").innerHTML =
      `<p class="empty-state">Bu sahada planlanan kuyu yok. Sağ üstten yeni plan ekleyebilirsiniz.</p>`;
  }
}

function renderPlanDropdown() {
  const sel = document.getElementById("planSelect");
  sel.innerHTML = state.plans
    .map((p) => `<option value="${p.planId}">${escapeHtml(p.planName)}</option>`)
    .join("");
}

function renderWellsOnMap(wells) {
  layerWells.clearLayers();
  wells.forEach((w) => {
    if (w.trajectoryGeoJson) {
      try {
        L.geoJSON(JSON.parse(w.trajectoryGeoJson), {
          style: { color: "#0284c7", weight: 2.5, opacity: 0.7 },
        }).addTo(layerWells);
      } catch (_) {}
    }

    L.circleMarker([w.lat, w.lon], {
      radius: 6,
      fillColor: "#0f172a",
      color: "#38bdf8",
      weight: 2,
      fillOpacity: 1,
    })
      .bindPopup(`
        <strong>${escapeHtml(w.wellName)}</strong><br/>
        <span class="muted">Kule:</span> ${escapeHtml(w.rigCode || "-")}<br/>
        <span class="muted">RKB Kotu:</span> ${w.rkbElevationM} m MSL<br/>
        <span class="muted">CRS:</span> EPSG:${w.rawSrid} → EPSG:${w.analysisSrid}<br/>
        <span class="muted">Toplam NPT:</span> <strong>${w.totalNptHours} saat</strong>
      `)
      .addTo(layerWells);
  });
}

async function onPlanChanged(planId) {
  const plan = state.plans.find((p) => p.planId === Number(planId));
  if (!plan) return;
  state.selectedPlan = plan;
  document.getElementById("planDesc").textContent = plan.description || "";

  layerPlan.clearLayers();
  if (plan.trajectoryGeoJson) {
    const gj = L.geoJSON(JSON.parse(plan.trajectoryGeoJson), {
      style: { color: "#d97706", weight: 4, dashArray: "8, 6" },
    })
      .bindPopup(`<strong>Plan: ${escapeHtml(plan.planName)}</strong><br/>RKB: ${plan.rkbElevationM} m`)
      .addTo(layerPlan);
    const bounds = gj.getBounds();
    if (bounds.isValid()) map.fitBounds(bounds.pad(0.6));
  }

  await runRiskAnalysis();
}

async function runRiskAnalysis() {
  if (!state.selectedPlan) return;
  const hRadius = Number(document.getElementById("hRadiusRange").value);
  const vWindow = Number(document.getElementById("vWindowRange").value);

  let report;
  let eventsList;

  if (state.liveMode) {
    const [repRes, gjRes] = await Promise.all([
      apiGet(`/plans/${state.selectedPlan.planId}/risk-report?hRadius=${hRadius}&vWindow=${vWindow}`),
      apiGet(`/plans/${state.selectedPlan.planId}/risk-events.geojson?hRadius=${hRadius}&vWindow=${vWindow}`),
    ]);
    report = repRes;
    eventsList = (gjRes.features || []).map((f) => ({
      ...f.properties,
      lon: f.geometry.coordinates[0],
      lat: f.geometry.coordinates[1],
    }));
  } else {
    report = PREVIEW_DATA.riskReport;
    eventsList = PREVIEW_DATA.riskEvents;
  }

  renderKpis(report.summary);
  renderRiskZonesTable(report.zones || []);
  renderRiskEvents(eventsList);
}

function renderKpis(summary) {
  document.getElementById("kpiEvents").textContent = summary.totalMatchedEvents ?? 0;
  document.getElementById("kpiNpt").textContent = `${summary.totalHistoricalNptHours ?? 0} sa`;
  document.getElementById("kpiFormation").textContent = summary.topFormation || "—";
  document.getElementById("kpiScore").textContent = summary.highestRiskScore ?? 0;
}

function renderRiskZonesTable(zones) {
  const el = document.getElementById("riskZonesContainer");
  if (!zones.length) {
    el.innerHTML = `<p class="empty-state">Seçilen yanal/düşey pencerede geçmiş NPT risk olayı eşleşmedi.</p>`;
    return;
  }

  const maxScore = Math.max(...zones.map((z) => z.riskScore), 100);
  el.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>TVDSS Derinlik Aralığı</th>
          <th>Formasyon</th>
          <th>Risk Türü</th>
          <th>Komşu Kuyu</th>
          <th>Olay</th>
          <th>Toplam NPT</th>
          <th>En Yakın Mesafe</th>
          <th>Şiddet</th>
          <th>Risk Skoru</th>
        </tr>
      </thead>
      <tbody>
        ${zones
          .map((z) => {
            const pct = Math.min(100, Math.round((z.riskScore / maxScore) * 100));
            const color = SEVERITY_COLORS[z.maxSeverity] || "#2563eb";
            return `
              <tr>
                <td class="mono">${z.tvdssBinStartM} – ${z.tvdssBinEndM} m</td>
                <td><strong>${escapeHtml(z.formationName)}</strong></td>
                <td>${escapeHtml(formatEventType(z.eventType))}</td>
                <td class="mono">${z.offsetWellCount}</td>
                <td class="mono">${z.eventCount}</td>
                <td class="mono"><strong>${z.totalNptHours} sa</strong></td>
                <td class="mono">${z.minHorizontalDistM} m</td>
                <td><span class="sev-badge sev-${z.maxSeverity}">${z.maxSeverity}</span></td>
                <td class="mono">
                  <span class="score-bar-track">
                    <span class="score-bar-fill" style="width:${pct}%;background:${color}"></span>
                  </span>
                  <strong>${z.riskScore}</strong>
                </td>
              </tr>`;
          })
          .join("")}
      </tbody>
    </table>`;
}

function renderRiskEvents(events) {
  layerRiskEvents.clearLayers();
  state.eventMarkers.clear();

  events.forEach((ev) => {
    const color = SEVERITY_COLORS[ev.severity] || "#2563eb";
    const marker = L.circleMarker([ev.lat, ev.lon], {
      radius: ev.severity === "CRITICAL" ? 8 : 6.5,
      fillColor: color,
      color: "#ffffff",
      weight: 1.8,
      fillOpacity: 0.92,
    }).bindPopup(`
      <div style="max-width:280px">
        <span class="sev-badge sev-${ev.severity}">${ev.severity}</span>
        <strong> ${escapeHtml(formatEventType(ev.eventType))}</strong><br/>
        <small class="muted">${escapeHtml(ev.wellName)} · ${escapeHtml(ev.formationName)} · ${escapeHtml(ev.reportDate)}</small>
        <hr style="margin:6px 0;border:none;border-top:1px solid #e2e8f0"/>
        <div class="mono" style="font-size:11.5px">
          MD: ${ev.mdStartM} m · TVDSS: ${ev.tvdssM} m<br/>
          Yanal Mesafe: <strong>${ev.horizontalDistM} m</strong> · ΔZ: ${ev.verticalDiffM} m<br/>
          NPT: <strong>${ev.nptHours} saat</strong> (IADC: ${escapeHtml(ev.iadcCode || "-")})
        </div>
        <p style="margin-top:6px;font-size:12px;color:#334155">"${escapeHtml(ev.rawDdrText)}"</p>
      </div>
    `);
    marker.addTo(layerRiskEvents);
    state.eventMarkers.set(ev.eventId, marker);
  });

  const container = document.getElementById("eventsTableContainer");
  if (!events.length) {
    container.innerHTML = `<p class="empty-state">Eşleşen komşu DDR olayı yok.</p>`;
    return;
  }

  container.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Komşu Kuyu</th>
          <th>Formasyon</th>
          <th>Olay</th>
          <th>MD / TVDSS</th>
          <th>Yanal / ΔZ</th>
          <th>NPT</th>
          <th>Ham DDR Metni (Kanıt)</th>
        </tr>
      </thead>
      <tbody>
        ${events
          .map(
            (e) => `
          <tr class="clickable" data-event-id="${e.eventId}">
            <td><strong>${escapeHtml(e.wellName)}</strong><br/><span class="muted mono">${escapeHtml(e.reportDate)}</span></td>
            <td>${escapeHtml(e.formationName)}</td>
            <td><span class="sev-badge sev-${e.severity}">${escapeHtml(formatEventType(e.eventType))}</span></td>
            <td class="mono">${e.mdStartM} m<br/><span class="muted">${e.tvdssM} m</span></td>
            <td class="mono">${e.horizontalDistM} m<br/><span class="muted">±${e.verticalDiffM} m</span></td>
            <td class="mono"><strong>${e.nptHours} sa</strong></td>
            <td class="ddr-snippet">${escapeHtml(e.rawDdrText)}</td>
          </tr>`
          )
          .join("")}
      </tbody>
    </table>`;

  container.querySelectorAll("tr.clickable").forEach((tr) => {
    tr.addEventListener("click", () => {
      const id = Number(tr.dataset.eventId);
      const marker = state.eventMarkers.get(id);
      if (marker) {
        map.setView(marker.getLatLng(), 14);
        marker.openPopup();
      }
    });
  });
}

async function loadAuditPanels() {
  const [crsRows, fedRes] = await Promise.all([
    apiGet("/audit/crs-verifications"),
    apiGet("/federation/npt-cost"),
  ]);

  const crsEl = document.getElementById("crsAuditContainer");
  crsEl.innerHTML = crsRows.length
    ? `<table>
        <thead><tr><th>Kaynak → Hedef</th><th>Kontrol</th><th>ΔE (m)</th><th>ΔN (m)</th><th>Radyal Fark</th></tr></thead>
        <tbody>${crsRows
          .map(
            (r) => `<tr>
              <td class="mono">EPSG:${r.sourceSrid} → ${r.targetSrid}</td>
              <td>${escapeHtml(r.controlPoint)}</td>
              <td class="mono">${r.deltaEastingM}</td>
              <td class="mono">${r.deltaNorthingM}</td>
              <td class="mono"><strong>${r.radialDiffM} m</strong></td>
            </tr>`
          )
          .join("")}</tbody>
      </table>`
    : `<p class="empty-state">CRS doğrulama kaydı henüz yok (<code class="mono">make etl</code> çalıştırın).</p>`;

  const fedEl = document.getElementById("federationContainer");
  if (!fedRes.federationEnabled) {
    fedEl.innerHTML = `<p class="empty-state">Federasyon profili kapalı. Etkinleştirmek için: <code class="mono">make up-federation && make federation-init</code></p>`;
  } else {
    fedEl.innerHTML = `<table>
      <thead><tr><th>Kuyu</th><th>Formasyon</th><th>NPT (sa)</th><th>Günlük Ücret</th><th>Tahmini Maliyet</th></tr></thead>
      <tbody>${fedRes.rows
        .slice(0, 10)
        .map(
          (r) => `<tr>
            <td>${escapeHtml(r.wellName)}</td>
            <td>${escapeHtml(r.formationName || "-")}</td>
            <td class="mono">${r.totalNptHours}</td>
            <td class="mono">$${Number(r.dayRateUsd || 0).toLocaleString("en-US")}</td>
            <td class="mono"><strong>$${Number(r.estimatedNptCostUsd || 0).toLocaleString("en-US")}</strong></td>
          </tr>`
        )
        .join("")}</tbody>
    </table>`;
  }
}

function renderAuditFallback() {
  document.getElementById("crsAuditContainer").innerHTML =
    `<p class="empty-state">Canlı PostGIS bağlantısı kurulduğunda ED50 → TUREF dönüşüm sapma ölçümleri burada listelenir.</p>`;
  document.getElementById("federationContainer").innerHTML =
    `<p class="empty-state">MSSQL (tds_fdw) ve Oracle WELL_MASTER birleşik maliyet raporu canlı modda görüntülenir.</p>`;
}

function bindUIEvents() {
  document.getElementById("fieldSelect").addEventListener("change", (e) => onFieldChanged(e.target.value));
  document.getElementById("planSelect").addEventListener("change", (e) => onPlanChanged(e.target.value));

  const hRange = document.getElementById("hRadiusRange");
  const vRange = document.getElementById("vWindowRange");
  hRange.addEventListener("input", () => (document.getElementById("hRadiusVal").textContent = hRange.value));
  vRange.addEventListener("input", () => (document.getElementById("vWindowVal").textContent = vRange.value));
  document.getElementById("btnRunAnalysis").addEventListener("click", runRiskAnalysis);

  document.getElementById("chkWells").addEventListener("change", (e) => {
    e.target.checked ? layerWells.addTo(map) : map.removeLayer(layerWells);
  });
  document.getElementById("chkRiskEvents").addEventListener("change", (e) => {
    e.target.checked ? layerRiskEvents.addTo(map) : map.removeLayer(layerRiskEvents);
  });
  document.getElementById("chkWmsHeatmap").addEventListener("change", (e) => {
    e.target.checked ? layerWmsHeatmap.addTo(map) : map.removeLayer(layerWmsHeatmap);
  });

  // Sekme geçişleri
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });

  // Yeni Plan Modalı
  const modal = document.getElementById("planModal");
  document.getElementById("btnOpenPlanModal").addEventListener("click", () => modal.classList.remove("hidden"));
  document.getElementById("btnClosePlanModal").addEventListener("click", () => modal.classList.add("hidden"));

  document.getElementById("planForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = document.getElementById("planFormMsg");
    if (!state.liveMode) {
      msg.textContent = "Yeni plan kaydetmek için Docker ile API'yi başlatın (make up).";
      return;
    }

    try {
      const stations = document
        .getElementById("inpStations")
        .value.trim()
        .split("\n")
        .map((line) => {
          const [md, inc, azi] = line.split(",").map((x) => parseFloat(x.trim()));
          return { mdM: md, incDeg: inc, aziDeg: azi };
        });

      const body = {
        fieldId: state.selectedField.fieldId,
        planName: document.getElementById("inpPlanName").value.trim(),
        description: "Web arayüzünden Minimum Curvature ile oluşturulan 3B kuyu planı",
        rkbElevationM: parseFloat(document.getElementById("inpRkb").value),
        surfaceLon: parseFloat(document.getElementById("inpLon").value),
        surfaceLat: parseFloat(document.getElementById("inpLat").value),
        stations,
      };

      const res = await fetch(`${API_BASE}/plans`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error(await res.text());
      const created = await res.json();
      modal.classList.add("hidden");
      msg.textContent = "";
      await onFieldChanged(state.selectedField.fieldId);
      document.getElementById("planSelect").value = created.planId;
      await onPlanChanged(created.planId);
    } catch (err) {
      msg.textContent = `Hata: ${err.message}`;
    }
  });
}

init();
