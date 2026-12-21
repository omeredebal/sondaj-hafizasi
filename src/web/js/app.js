/* ============================================================================
 * Sondaj Hafızası — 3B CBS İş İstasyonu Arayüz Kontrolcüsü
 * Logo renk sistemi: Navy #0E2233 · Teal #235A5C · Sondaj Turuncusu #D9560B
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

const SEVERITY_LABELS = {
  CRITICAL: "Kritik",
  HIGH: "Yüksek",
  MEDIUM: "Orta",
  LOW: "Düşük",
};

const SEVERITY_COLORS = {
  CRITICAL: "#b91c1c",
  HIGH: "#d9560b",
  MEDIUM: "#235a5c",
  LOW: "#157347",
};

const PREVIEW_DATA = {
  fields: [
    {
      fieldId: 1,
      fieldCode: "GABAR-SYN",
      name: "Gabar Dağlık Kara Sahası (Sentetik)",
      regionCode: "SIRNAK",
      analysisSrid: 5258,
      centerLon: 42.32,
      centerLat: 37.45,
      description: "ED50 UTM 38N (23038) → TUREF TM42 (5258). RKB 1.180–1.520 m.",
      isSynthetic: true,
    },
  ],
  wells: [
    { wellId: 1, wellName: "GBR-1 (Sentetik)", rigCode: "TP1500-KY1", rkbElevationM: 1245, rawSrid: 23038, analysisSrid: 5258, lon: 42.314, lat: 37.454, totalNptHours: 58.5 },
    { wellId: 2, wellName: "GBR-2 (Sentetik)", rigCode: "TP1500-SO1", rkbElevationM: 1410, rawSrid: 23038, analysisSrid: 5258, lon: 42.326, lat: 37.448, totalNptHours: 72.0 },
  ],
  plans: [
    {
      planId: 1,
      fieldId: 1,
      fieldCode: "GABAR-SYN",
      planName: "GBR-PLAN-2026-01",
      description: "Mardin Grubu hedefli planlanan kuyu (Önizleme Modu).",
      rkbElevationM: 1350,
      analysisSrid: 5258,
      trajectoryGeoJson: JSON.stringify({
        type: "LineString",
        coordinates: [[42.319, 37.451], [42.321, 37.449], [42.324, 37.446]],
      }),
    },
  ],
  riskReport: {
    summary: { riskZoneCount: 2, totalMatchedEvents: 4, totalHistoricalNptHours: 99.5, highestRiskScore: 94.2, topFormation: "Mardin Grubu" },
    zones: [
      { tvdssBinStartM: 1800, tvdssBinEndM: 2000, formationName: "Mardin Grubu", eventType: "LOST_CIRCULATION", offsetWellCount: 2, eventCount: 3, totalNptHours: 68.5, avgNptHours: 22.8, minHorizontalDistM: 410.5, maxSeverity: "CRITICAL", riskScore: 94.2 },
      { tvdssBinStartM: 1400, tvdssBinEndM: 1600, formationName: "Karaboğaz", eventType: "KICK", offsetWellCount: 1, eventCount: 1, totalNptHours: 31.0, avgNptHours: 31.0, minHorizontalDistM: 520.0, maxSeverity: "CRITICAL", riskScore: 56.1 },
    ],
  },
  riskEvents: [
    { eventId: 101, wellName: "GBR-1 (Sentetik)", reportDate: "2024-06-12", mdStartM: 3210, tvdssM: 1915, horizontalDistM: 410.5, verticalDiffM: 18.2, iadcCode: "LC", eventType: "LOST_CIRCULATION", severity: "CRITICAL", nptHours: 32.5, formationName: "Mardin Grubu", rawDdrText: "Mardin Grubu karstik dolomitik kireçtaşında ağır çamur kaçağı ve tam kayıp sirkülasyon oluştu.", lon: 42.316, lat: 37.452 },
  ],
};

const state = {
  liveMode: false,
  fields: [],
  plans: [],
  selectedField: null,
  selectedPlan: null,
  planCoords: [],
  currentEvents: [],
  eventMarkers: new Map(),
  debounceTimer: null,
  activeBasemap: "topo",
};

// ============================================================================
// Harita & Canvas Renderer (Pan/Zoom sırasında sıfır SVG koridor titremesi)
// ============================================================================
const canvasRenderer = L.canvas({ padding: 0.5 });
const map = L.map("map", {
  zoomControl: true,
  preferCanvas: true,
  renderer: canvasRenderer,
  zoomSnap: 0.25,
  zoomDelta: 0.5,
  wheelPxPerZoomLevel: 140,
  wheelDebounceTime: 25,
  zoomAnimation: true,
  markerZoomAnimation: true,
}).setView([37.65, 41.0], 7);
L.control.scale({ metric: true, imperial: false, position: "bottomright" }).addTo(map);

function focusMapPoint(latLng) {
  if (map.getZoom() < 13) {
    map.setView(latLng, 14, { animate: true });
  } else {
    map.panTo(latLng, { animate: true, duration: 0.35, easeLinearity: 0.25 });
  }
}

const basemaps = {
  topo: L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
    { attribution: "Esri World Topo", maxZoom: 18 }
  ),
  canvas: L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    { attribution: "Esri Light Gray Canvas", maxZoom: 16 }
  ),
  satellite: L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { attribution: "Esri World Imagery", maxZoom: 18 }
  ),
};

basemaps.topo.addTo(map);

const layerCorridor = L.layerGroup().addTo(map);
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

map.on("mousemove", (e) => {
  const latStr = Math.abs(e.latlng.lat).toFixed(4);
  const lonStr = Math.abs(e.latlng.lng).toFixed(4);
  const ns = e.latlng.lat >= 0 ? "K" : "G";
  const ew = e.latlng.lng >= 0 ? "D" : "B";
  document.getElementById("mapCoords").textContent = `${latStr}° ${ns} · ${lonStr}° ${ew}`;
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

function formatSeverity(code) {
  return SEVERITY_LABELS[code] || code;
}

function paintRangeFill(input) {
  const min = Number(input.min);
  const max = Number(input.max);
  const val = Number(input.value);
  const pct = ((val - min) / (max - min)) * 100;
  input.style.background = `linear-gradient(to right, #235a5c 0%, #235a5c ${pct}%, #dfe4e5 ${pct}%, #dfe4e5 100%)`;
}

// ============================================================================
// Başlatma
// ============================================================================
async function init() {
  bindUIEvents();
  paintRangeFill(document.getElementById("hRadiusRange"));
  paintRangeFill(document.getElementById("vWindowRange"));

  const indicator = document.getElementById("statusBadge");
  const statusText = document.getElementById("statusText");

  try {
    const health = await apiGet("/health");
    state.liveMode = true;
    indicator.className = "status-indicator online";
    statusText.textContent = `PostGIS · ${health.wellCount} kuyu · ${health.eventCount} olay`;

    state.fields = await apiGet("/fields");
    await loadAuditPanels();
  } catch (_) {
    state.liveMode = false;
    indicator.className = "status-indicator preview";
    statusText.textContent = "Önizleme Modu";
    state.fields = PREVIEW_DATA.fields;
    renderAuditFallback();
  }

  renderFieldDropdown();
  if (state.fields.length > 0) {
    await onFieldChanged(state.fields[0].fieldId);
  }
}

function shortFieldName(name) {
  return String(name ?? "").replace(/\s*\([^)]*\)\s*/g, "").trim();
}

function conciseFieldSummary(field) {
  if (field.fieldCode === "GABAR-SYN") return "ED50 UTM 38N (23038) → TUREF TM42 · RKB 1180–1520 m";
  if (field.fieldCode === "BATMAN-SYN") return "ED50 UTM 37N (23037) → TUREF TM42 · RKB 640–725 m";
  if (field.fieldCode === "ADIYAMAN-SYN") return "ED50 UTM 37N (23037) → TUREF TM39 · RKB 720–860 m";
  if (field.fieldCode === "TRAKYA-SYN") return "ED50 UTM 35N (23035) → TUREF TM27 · RKB 68–142 m";
  if (field.fieldCode === "VOLVE-15-9") return "ED50 UTM 31N (23031) → ETRS89 UTM 31N · Blok 15/9";
  return field.description || "";
}

const CHECK_SVG = `<svg class="opt-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>`;
const TRASH_SVG = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>`;

function closeAllDropdowns() {
  document.querySelectorAll(".dropdown.open").forEach((dd) => {
    dd.classList.remove("open");
    const btn = dd.querySelector(".dropdown-trigger");
    if (btn) btn.setAttribute("aria-expanded", "false");
  });
}

function toggleDropdown(dropdownId) {
  const target = document.getElementById(dropdownId);
  const willOpen = !target.classList.contains("open");
  closeAllDropdowns();
  if (willOpen) {
    target.classList.add("open");
    const btn = target.querySelector(".dropdown-trigger");
    if (btn) btn.setAttribute("aria-expanded", "true");
  }
}

function renderFieldDropdown() {
  const menu = document.getElementById("fieldMenu");
  const activeId = state.selectedField?.fieldId;
  menu.innerHTML = state.fields
    .map((f) => {
      const sel = f.fieldId === activeId ? "selected" : "";
      const kind = f.isSynthetic ? "Sentetik" : "Açık Veri";
      return `
        <li class="dropdown-option ${sel}" role="option" aria-selected="${Boolean(sel)}" data-field-id="${f.fieldId}">
          <div class="opt-main">
            <span class="opt-title">${escapeHtml(shortFieldName(f.name))}</span>
            <span class="opt-sub">${escapeHtml(f.regionCode)} · ${kind}</span>
          </div>
          <div class="opt-right">
            <span class="opt-srid mono">EPSG:${f.analysisSrid}</span>
            ${CHECK_SVG}
          </div>
        </li>`;
    })
    .join("");

  menu.querySelectorAll(".dropdown-option").forEach((li) => {
    li.addEventListener("click", () => {
      closeAllDropdowns();
      onFieldChanged(Number(li.dataset.fieldId));
    });
  });

  if (state.selectedField) {
    document.getElementById("fieldTriggerText").textContent = shortFieldName(state.selectedField.name);
  }
}

async function onFieldChanged(fieldId) {
  const field = state.fields.find((f) => f.fieldId === Number(fieldId));
  if (!field) return;
  state.selectedField = field;
  renderFieldDropdown();

  document.getElementById("lblSrid").textContent = `EPSG:${field.analysisSrid}`;
  document.getElementById("lblRegion").textContent = field.regionCode;
  const descEl = document.getElementById("fieldDesc");
  descEl.textContent = conciseFieldSummary(field);
  descEl.title = field.description || "";

  const tag = document.getElementById("fieldDataBadge");
  tag.textContent = field.isSynthetic ? "Sentetik" : "Açık Veri";
  tag.className = `meta-tag ${field.isSynthetic ? "synthetic" : "real"}`;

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
    layerCorridor.clearLayers();
    layerRiskEvents.clearLayers();
    document.getElementById("lblPlanRkb").textContent = "—";
    document.getElementById("riskZonesContainer").innerHTML =
      `<p class="empty">Bu sahada planlanan kuyu bulunmuyor. Sağ üstten yeni plan ekleyebilirsiniz.</p>`;
  }
}

function renderPlanDropdown() {
  const menu = document.getElementById("planMenu");
  const activeId = state.selectedPlan?.planId;
  if (!state.plans.length) {
    menu.innerHTML = `<li class="empty" style="padding:10px">Plan yok</li>`;
    document.getElementById("planTriggerText").textContent = "Plan yok";
    return;
  }

  menu.innerHTML = state.plans
    .map((p) => {
      const sel = p.planId === activeId ? "selected" : "";
      const sub = p.maxMdM
        ? `${Number(p.minMdM ?? 0).toFixed(0)}–${Number(p.maxMdM).toFixed(0)} m MD · RKB ${Number(p.rkbElevationM).toFixed(0)} m`
        : `RKB ${Number(p.rkbElevationM).toFixed(0)} m`;
      return `
        <li class="dropdown-option ${sel}" role="option" aria-selected="${Boolean(sel)}" data-plan-id="${p.planId}">
          <div class="opt-main">
            <span class="opt-title mono">${escapeHtml(p.planName)}</span>
            <span class="opt-sub mono">${sub}</span>
          </div>
          <div class="opt-right">
            ${CHECK_SVG}
            <button type="button" class="opt-del" data-del-plan-id="${p.planId}" data-del-plan-name="${escapeHtml(p.planName)}" title="Planı sil" aria-label="${escapeHtml(p.planName)} planını sil">
              ${TRASH_SVG}
            </button>
          </div>
        </li>`;
    })
    .join("");

  menu.querySelectorAll(".dropdown-option").forEach((li) => {
    li.addEventListener("click", (e) => {
      if (e.target.closest(".opt-del")) return;
      closeAllDropdowns();
      onPlanChanged(Number(li.dataset.planId));
    });
  });

  menu.querySelectorAll(".opt-del").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const id = Number(btn.dataset.delPlanId);
      const name = btn.dataset.delPlanName;
      if (!state.liveMode) return;
      if (!window.confirm(`"${name}" planını silmek istediğinize emin misiniz?`)) return;

      const res = await fetch(`${API_BASE}/plans/${id}`, { method: "DELETE" });
      if (res.ok) {
        closeAllDropdowns();
        if (state.selectedPlan?.planId === id) state.selectedPlan = null;
        await onFieldChanged(state.selectedField.fieldId);
      }
    });
  });

  if (state.selectedPlan) {
    document.getElementById("planTriggerText").textContent = state.selectedPlan.planName;
  }
}

function renderWellsOnMap(wells) {
  layerWells.clearLayers();
  wells.forEach((w) => {
    if (w.trajectoryGeoJson) {
      try {
        L.geoJSON(JSON.parse(w.trajectoryGeoJson), {
          style: { color: "#235a5c", weight: 2.2, opacity: 0.82 },
        }).addTo(layerWells);
      } catch (_) {}
    }

    L.circleMarker([w.lat, w.lon], {
      radius: 5.5,
      fillColor: "#0e2233",
      color: "#ffffff",
      weight: 2,
      fillOpacity: 1,
    })
      .bindTooltip(w.wellName, { direction: "top", offset: [0, -7] })
      .bindPopup(`
        <strong>${escapeHtml(w.wellName)}</strong><br/>
        <span style="color:#526575">Kule:</span> ${escapeHtml(w.rigCode || "-")}<br/>
        <span style="color:#526575">RKB Kotu:</span> <span class="mono">${w.rkbElevationM} m MSL</span><br/>
        <span style="color:#526575">CRS:</span> <span class="mono">EPSG:${w.rawSrid} → ${w.analysisSrid}</span><br/>
        <span style="color:#526575">Toplam NPT:</span> <strong class="mono">${w.totalNptHours} saat</strong>
      `)
      .addTo(layerWells);
  });
}

function buildCapsuleBufferLatLngs(coords, radiusM) {
  // Başlangıç ve bitiş noktası etrafında gerçek metrik tek parça kapsül (stadyum) tampon poligonu
  const p0 = coords[0];
  const p1 = coords[coords.length - 1];
  const midLatRad = (((p0[1] + p1[1]) / 2) * Math.PI) / 180;
  const mPerDegLat = 111320.0;
  const mPerDegLon = 111320.0 * Math.cos(midLatRad);

  const dx = (p1[0] - p0[0]) * mPerDegLon;
  const dy = (p1[1] - p0[1]) * mPerDegLat;
  const len = Math.hypot(dx, dy);

  const toLatLng = (baseLon, baseLat, offX, offY) => [
    baseLat + offY / mPerDegLat,
    baseLon + offX / mPerDegLon,
  ];

  // Düşey kuyuysa (yanal izdüşüm < 5 m) tek temiz daire poligonu çiz
  const steps = 28;
  const ring = [];
  if (len < 5.0) {
    for (let i = 0; i < steps * 2; i++) {
      const a = (i / (steps * 2)) * Math.PI * 2;
      ring.push(toLatLng(p0[0], p0[1], Math.cos(a) * radiusM, Math.sin(a) * radiusM));
    }
    return ring;
  }

  const baseAngle = Math.atan2(dy, dx);
  // Bitiş ucu yarım yayı (baseAngle - pi/2 -> baseAngle + pi/2)
  for (let i = 0; i <= steps; i++) {
    const a = baseAngle - Math.PI / 2 + (i / steps) * Math.PI;
    ring.push(toLatLng(p1[0], p1[1], Math.cos(a) * radiusM, Math.sin(a) * radiusM));
  }
  // Başlangıç ucu yarım yayı (baseAngle + pi/2 -> baseAngle + 3*pi/2)
  for (let i = 0; i <= steps; i++) {
    const a = baseAngle + Math.PI / 2 + (i / steps) * Math.PI;
    ring.push(toLatLng(p0[0], p0[1], Math.cos(a) * radiusM, Math.sin(a) * radiusM));
  }
  return ring;
}

function renderSearchCorridor(hRadiusM) {
  layerCorridor.clearLayers();
  if (!state.planCoords.length) return;

  const polygonLatLngs = buildCapsuleBufferLatLngs(state.planCoords, hRadiusM);
  L.polygon(polygonLatLngs, {
    renderer: canvasRenderer,
    color: "#235a5c",
    weight: 1.4,
    opacity: 0.55,
    fillColor: "#235a5c",
    fillOpacity: 0.08,
    dashArray: "5, 5",
    interactive: false,
  }).addTo(layerCorridor);
}

async function onPlanChanged(planId) {
  const plan = state.plans.find((p) => p.planId === Number(planId));
  if (!plan) return;
  state.selectedPlan = plan;
  renderPlanDropdown();

  document.getElementById("lblPlanRkb").textContent = `${Number(plan.rkbElevationM).toFixed(1)} m`;
  const planNote = document.getElementById("planDesc");
  const mdSpan = plan.maxMdM ? `${Number(plan.minMdM ?? 0).toFixed(0)} – ${Number(plan.maxMdM).toFixed(0)} m MD` : "";
  planNote.textContent = mdSpan ? `${plan.planName} · ${mdSpan} · RKB ${Number(plan.rkbElevationM).toFixed(0)} m` : (plan.description || "");
  planNote.title = plan.description || "";

  layerPlan.clearLayers();
  state.planCoords = [];

  if (plan.trajectoryGeoJson) {
    const parsed = JSON.parse(plan.trajectoryGeoJson);
    state.planCoords = parsed.coordinates || [];

    const gj = L.geoJSON(parsed, {
      style: { color: "#d9560b", weight: 3.5, dashArray: "7, 5" },
    })
      .bindPopup(`<strong>Plan: ${escapeHtml(plan.planName)}</strong><br/>RKB: ${plan.rkbElevationM} m MSL`)
      .addTo(layerPlan);

    const bounds = gj.getBounds();
    if (bounds.isValid()) map.fitBounds(bounds.pad(0.85));
  }

  await runRiskAnalysis();
}

async function runRiskAnalysis() {
  if (!state.selectedPlan) return;
  const hRadius = Number(document.getElementById("hRadiusRange").value);
  const vWindow = Number(document.getElementById("vWindowRange").value);
  const syncHint = document.getElementById("syncHint");
  syncHint.textContent = "Hesaplanıyor...";

  renderSearchCorridor(hRadius);

  let report;
  let eventsList;

  try {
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

    state.currentEvents = eventsList;
    renderKpis(report.summary);
    renderRiskZonesTable(report.zones || []);
    renderRiskEvents(eventsList);
    syncHint.textContent = "Güncel";
  } catch (err) {
    syncHint.textContent = "Hata";
    console.error(err);
  }
}

function renderKpis(summary) {
  document.getElementById("kpiEvents").textContent = summary.totalMatchedEvents ?? 0;
  document.getElementById("kpiNpt").textContent = `${Number(summary.totalHistoricalNptHours ?? 0).toFixed(1)} saat`;
  document.getElementById("kpiFormation").textContent = summary.topFormation || "—";
  document.getElementById("kpiScore").textContent = Number(summary.highestRiskScore ?? 0).toFixed(1);
}

function populatePlanModalDefaults() {
  const field = state.selectedField;
  if (!field) return;

  const prefixMap = {
    "GABAR-SYN": { prefix: "GBR", rkb: 1350, td: 4200, azi: 128 },
    "BATMAN-SYN": { prefix: "BTM", rkb: 685, td: 3550, azi: 135 },
    "ADIYAMAN-SYN": { prefix: "ADY", rkb: 790, td: 3650, azi: 132 },
    "TRAKYA-SYN": { prefix: "TRK", rkb: 105, td: 3150, azi: 118 },
    "VOLVE-15-9": { prefix: "VOLVE-15-9-F", rkb: 54.9, td: 3250, azi: 120 },
  };
  const cfg = prefixMap[field.fieldCode] || { prefix: "PLAN", rkb: 500, td: 3200, azi: 120 };
  const nextNo = String(state.plans.length + 1).padStart(2, "0");

  document.getElementById("inpPlanName").value =
    field.fieldCode === "VOLVE-15-9"
      ? `${cfg.prefix}-PLAN-${nextNo}`
      : `${cfg.prefix}-PLAN-2026-${nextNo}`;
  document.getElementById("inpRkb").value = cfg.rkb;
  document.getElementById("inpLon").value = field.centerLon.toFixed(4);
  document.getElementById("inpLat").value = field.centerLat.toFixed(4);

  const s = cfg.td;
  document.getElementById("inpStations").value = [
    `0, 0, 0`,
    `${Math.round(s * 0.16)}, 1.0, ${cfg.azi}`,
    `${Math.round(s * 0.34)}, 14.0, ${cfg.azi + 3}`,
    `${Math.round(s * 0.56)}, 20.0, ${cfg.azi + 5}`,
    `${Math.round(s * 0.78)}, 16.0, ${cfg.azi + 6}`,
    `${s}, 12.0, ${cfg.azi + 6}`,
  ].join("\n");
}

function renderRiskZonesTable(zones) {
  document.getElementById("cntZones").textContent = zones.length;
  const el = document.getElementById("riskZonesContainer");
  if (!zones.length) {
    el.innerHTML = `<p class="empty">Seçili yanal (${document.getElementById("hRadiusVal").textContent} m) ve düşey (±${document.getElementById("vWindowVal").textContent} m) pencerede geçmiş risk olayı eşleşmedi.</p>`;
    return;
  }

  el.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>TVDSS Derinlik</th>
          <th>Formasyon</th>
          <th>Risk Türü</th>
          <th class="num">Komşu Kuyu</th>
          <th class="num">Olay</th>
          <th class="num">Toplam NPT</th>
          <th class="num">En Yakın</th>
          <th>Şiddet</th>
          <th title="0–100 bileşik risk indeksi: 100 × (1 − e^(−(olay×15 + NPT×0.8 + yakınlık×25)/75))">Risk (0–100)</th>
        </tr>
      </thead>
      <tbody>
        ${zones
          .map((z) => {
            const pct = Math.max(4, Math.min(100, Math.round(z.riskScore)));
            const color = SEVERITY_COLORS[z.maxSeverity] || "#235a5c";
            return `
              <tr class="clickable" data-formation="${escapeHtml(z.formationName)}" data-event-type="${escapeHtml(z.eventType)}">
                <td class="mono">${z.tvdssBinStartM} – ${z.tvdssBinEndM} m</td>
                <td class="td-strong">${escapeHtml(z.formationName)}</td>
                <td>${escapeHtml(formatEventType(z.eventType))}</td>
                <td class="mono num">${z.offsetWellCount}</td>
                <td class="mono num">${z.eventCount}</td>
                <td class="mono num td-strong">${Number(z.totalNptHours).toFixed(1)} sa</td>
                <td class="mono num">${Number(z.minHorizontalDistM).toFixed(1)} m</td>
                <td><span class="sev sev-${z.maxSeverity}">${formatSeverity(z.maxSeverity)}</span></td>
                <td>
                  <div class="score-cell">
                    <span class="score-track">
                      <span class="score-fill" style="width:${pct}%;background:${color}"></span>
                    </span>
                    <span class="mono td-strong score-val">${Number(z.riskScore).toFixed(1)}</span>
                  </div>
                </td>
              </tr>`;
          })
          .join("")}
      </tbody>
    </table>`;

  // Risk profilindeki bir satıra tıklandığında ilgili olay haritada odaklanır
  el.querySelectorAll("tr.clickable").forEach((tr) => {
    tr.addEventListener("click", () => {
      el.querySelectorAll("tr.row-selected").forEach((r) => r.classList.remove("row-selected"));
      tr.classList.add("row-selected");
      const form = tr.dataset.formation;
      const evType = tr.dataset.eventType;
      const match = state.currentEvents.find(
        (e) => e.formationName === form && e.eventType === evType
      );
      if (match) {
        const marker = state.eventMarkers.get(match.eventId);
        if (marker) {
          focusMapPoint(marker.getLatLng());
          marker.openPopup();
        }
      }
    });
  });
}

function renderRiskEvents(events) {
  document.getElementById("cntEvents").textContent = events.length;
  layerRiskEvents.clearLayers();
  state.eventMarkers.clear();

  events.forEach((ev) => {
    const color = SEVERITY_COLORS[ev.severity] || "#235a5c";
    const marker = L.circleMarker([ev.lat, ev.lon], {
      radius: ev.severity === "CRITICAL" ? 7.5 : 6.2,
      fillColor: color,
      color: "#ffffff",
      weight: 2,
      fillOpacity: 0.96,
    }).bindPopup(`
      <div style="max-width:295px">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:4px">
          <strong>${escapeHtml(formatEventType(ev.eventType))}</strong>
          <span class="sev sev-${ev.severity}">${formatSeverity(ev.severity)}</span>
        </div>
        <div style="color:#526575;font-size:11.5px;margin-bottom:7px">
          ${escapeHtml(ev.wellName)} · ${escapeHtml(ev.formationName)} · ${escapeHtml(ev.reportDate)}
        </div>
        <div class="mono" style="font-size:11.5px;padding:6px 8px;background:#f0f2f1;border-radius:5px;margin-bottom:7px;color:#0e2233">
          MD ${ev.mdStartM} m · TVDSS ${ev.tvdssM} m<br/>
          Yanal ${ev.horizontalDistM} m · ΔZ ±${ev.verticalDiffM} m · NPT ${ev.nptHours} sa
        </div>
        <div style="font-size:12px;color:#2b3e4f">"${escapeHtml(ev.rawDdrText)}"</div>
      </div>
    `);
    marker.addTo(layerRiskEvents);
    state.eventMarkers.set(ev.eventId, marker);
  });

  const container = document.getElementById("eventsTableContainer");
  if (!events.length) {
    container.innerHTML = `<p class="empty">Eşleşen komşu DDR olayı bulunmuyor.</p>`;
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
          <th>Ham DDR Kanıtı</th>
        </tr>
      </thead>
      <tbody>
        ${events
          .map(
            (e) => `
          <tr class="clickable" data-event-id="${e.eventId}">
            <td><span class="td-strong">${escapeHtml(e.wellName)}</span><br/><span class="mono" style="font-size:11px;color:#526575">${escapeHtml(e.reportDate)}</span></td>
            <td class="td-strong">${escapeHtml(e.formationName)}</td>
            <td><span class="sev sev-${e.severity}">${escapeHtml(formatEventType(e.eventType))}</span></td>
            <td class="mono">${e.mdStartM} m<br/><span style="color:#526575">${e.tvdssM} m</span></td>
            <td class="mono">${e.horizontalDistM} m<br/><span style="color:#526575">±${e.verticalDiffM} m</span></td>
            <td class="mono td-strong">${e.nptHours} sa</td>
            <td class="ddr-text">${escapeHtml(e.rawDdrText)}</td>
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
        focusMapPoint(marker.getLatLng());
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
        <thead><tr><th>Dönüşüm</th><th>Kontrol Kuyusu</th><th class="num">ΔE (m)</th><th class="num">ΔN (m)</th><th class="num">Radyal Fark</th></tr></thead>
        <tbody>${crsRows
          .map(
            (r) => `<tr>
              <td class="mono nowrap">EPSG:${r.sourceSrid} → ${r.targetSrid}</td>
              <td class="td-strong nowrap">${escapeHtml(r.controlPoint)}</td>
              <td class="mono num nowrap">${Number(r.deltaEastingM).toFixed(3)}</td>
              <td class="mono num nowrap">${Number(r.deltaNorthingM).toFixed(3)}</td>
              <td class="mono num td-strong nowrap">${Number(r.radialDiffM).toFixed(3)} m</td>
            </tr>`
          )
          .join("")}</tbody>
      </table>`
    : `<p class="empty">Henüz CRS doğrulama kaydı yok.</p>`;

  const fedEl = document.getElementById("federationContainer");
  if (!fedRes.federationEnabled) {
    fedEl.innerHTML = `<p class="empty">Federasyon profili pasif. Etkinleştirmek için: <code class="mono">make up-federation &amp;&amp; make federation-init</code></p>`;
  } else {
    fedEl.innerHTML = `<table>
      <thead><tr><th>Kuyu</th><th>Formasyon</th><th class="num">NPT</th><th class="num">Günlük Ücret</th><th class="num">Tahmini Maliyet</th></tr></thead>
      <tbody>${fedRes.rows
        .slice(0, 12)
        .map(
          (r) => `<tr>
            <td class="td-strong nowrap">${escapeHtml(r.wellName)}</td>
            <td class="nowrap">${escapeHtml(r.formationName || "-")}</td>
            <td class="mono num nowrap">${Number(r.totalNptHours).toFixed(1)} sa</td>
            <td class="mono num nowrap">$${Number(r.dayRateUsd || 0).toLocaleString("en-US")}</td>
            <td class="mono num td-strong nowrap">$${Number(r.estimatedNptCostUsd || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</td>
          </tr>`
        )
        .join("")}</tbody>
    </table>`;
  }
}

function renderAuditFallback() {
  document.getElementById("crsAuditContainer").innerHTML =
    `<p class="empty">Canlı PostGIS bağlantısı aktifken ED50 → TUREF sapma kayıtları burada listelenir.</p>`;
  document.getElementById("federationContainer").innerHTML =
    `<p class="empty">MSSQL (tds_fdw) ve Oracle WELL_MASTER maliyet görünümü canlı modda listelenir.</p>`;
}

function switchBasemap(key) {
  if (!basemaps[key] || state.activeBasemap === key) return;
  map.removeLayer(basemaps[state.activeBasemap]);
  basemaps[key].addTo(map);
  basemaps[key].bringToBack();
  state.activeBasemap = key;

  document.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.basemap === key);
  });
}

function scheduleRiskRefresh() {
  clearTimeout(state.debounceTimer);
  state.debounceTimer = setTimeout(runRiskAnalysis, 180);
}

function bindUIEvents() {
  document.getElementById("fieldTrigger").addEventListener("click", (e) => {
    e.stopPropagation();
    toggleDropdown("fieldDropdown");
  });
  document.getElementById("planTrigger").addEventListener("click", (e) => {
    e.stopPropagation();
    toggleDropdown("planDropdown");
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".dropdown")) closeAllDropdowns();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeAllDropdowns();
  });

  const hRange = document.getElementById("hRadiusRange");
  const vRange = document.getElementById("vWindowRange");
  hRange.addEventListener("input", () => {
    paintRangeFill(hRange);
    document.getElementById("hRadiusVal").textContent = hRange.value;
    renderSearchCorridor(Number(hRange.value));
    scheduleRiskRefresh();
  });
  vRange.addEventListener("input", () => {
    paintRangeFill(vRange);
    document.getElementById("vWindowVal").textContent = vRange.value;
    scheduleRiskRefresh();
  });

  document.getElementById("chkWells").addEventListener("change", (e) => {
    e.target.checked ? layerWells.addTo(map) : map.removeLayer(layerWells);
  });
  document.getElementById("chkRiskEvents").addEventListener("change", (e) => {
    e.target.checked ? layerRiskEvents.addTo(map) : map.removeLayer(layerRiskEvents);
  });
  document.getElementById("chkCorridor").addEventListener("change", (e) => {
    e.target.checked ? layerCorridor.addTo(map) : map.removeLayer(layerCorridor);
  });
  document.getElementById("chkWmsHeatmap").addEventListener("change", (e) => {
    e.target.checked ? layerWmsHeatmap.addTo(map) : map.removeLayer(layerWmsHeatmap);
  });

  document.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchBasemap(btn.dataset.basemap));
  });

  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-body").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });

  const modal = document.getElementById("planModal");
  const closeModal = () => modal.classList.add("hidden");
  document.getElementById("btnOpenPlanModal").addEventListener("click", () => {
    populatePlanModalDefaults();
    modal.classList.remove("hidden");
  });
  document.getElementById("btnClosePlanModal").addEventListener("click", closeModal);
  document.getElementById("btnCancelPlanModal").addEventListener("click", closeModal);
  document.getElementById("btnCloseLiveAlert").addEventListener("click", () => {
    document.getElementById("liveAlertPanel").classList.add("hidden");
  });

  document.getElementById("planForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = document.getElementById("planFormMsg");
    if (!state.liveMode) {
      msg.textContent = "Yeni plan kaydetmek için Docker servislerini başlatın.";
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
        description: "Minimum Curvature ile oluşturulan 3B kuyu planı",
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
      closeModal();
      msg.textContent = "";
      await onFieldChanged(state.selectedField.fieldId);
      await onPlanChanged(created.planId);
    } catch (err) {
      msg.textContent = `Hata: ${err.message}`;
    }
  });
}

async function connectRealtimeAlerts() {
  if (!state.liveMode || typeof signalR === "undefined") return;
  const hubUrl = window.location.protocol === "file:"
    ? "http://localhost:5051/hubs/alerts"
    : "/hubs/alerts";

  try {
    const conn = new signalR.HubConnectionBuilder()
      .withUrl(hubUrl)
      .withAutomaticReconnect([3000, 10000, 30000])
      .configureLogging(signalR.LogLevel.Error)
      .build();

    conn.on("DrillingAlert", (payload) => {
      const panel = document.getElementById("liveAlertPanel");
      const list = document.getElementById("liveAlertList");
      panel.classList.remove("hidden");

      const li = document.createElement("li");
      li.innerHTML = `
        <span class="sev sev-${escapeHtml(payload.severity)}">${formatSeverity(payload.severity)}</span>
        <strong class="mono"> ${escapeHtml(payload.rigCode)} · ${payload.bitMdM} m</strong><br/>
        ${escapeHtml(payload.message)}
      `;
      list.prepend(li);
      while (list.children.length > 6) list.removeChild(list.lastChild);
    });

    await conn.start();
    const statusText = document.getElementById("statusText");
    if (!statusText.textContent.includes("Canlı İzleme")) {
      statusText.textContent += " · Canlı İzleme";
    }
  } catch (_) {
    // Faz 3 (--profile realtime) kapalıyken sessizce pasif kalır
  }
}

init().then(connectRealtimeAlerts);
