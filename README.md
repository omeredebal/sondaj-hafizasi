<div align="center">
  <img src="src/web/assets/logo-mark.png" alt="Sondaj Hafızası Logo" width="88" />
  <h1>Sondaj Hafızası</h1>
  <p><strong>3B CBS Tabanlı Sondaj Risk Analizi ve Kurumsal Hafıza Sistemi</strong></p>

  <p>
    <a href="https://github.com/omeredebal/sondaj-hafizasi/actions/workflows/ci.yml">
      <img src="https://github.com/omeredebal/sondaj-hafizasi/actions/workflows/ci.yml/badge.svg" alt="CI" />
    </a>
    <img src="https://img.shields.io/badge/PostgreSQL_16_+_PostGIS_3.7-336791?logo=postgresql&logoColor=white" alt="PostGIS" />
    <img src="https://img.shields.io/badge/.NET_8_LTS-512BD4?logo=dotnet&logoColor=white" alt=".NET 8" />
    <img src="https://img.shields.io/badge/Python_3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12" />
    <img src="https://img.shields.io/badge/GeoServer_2.28-0092C8" alt="GeoServer" />
    <img src="https://img.shields.io/badge/License-MIT-235A5C" alt="MIT License" />
  </p>

  <br />
  <img src="docs/assets/dashboard-preview.jpg" alt="Sondaj Hafızası — 3B CBS Risk Analizi Arayüzü" width="100%" />
  <p><em>Batman Kara Sahası (Sentetik, TUREF TM42 / EPSG:5258) — 3B arama koridoru, TVDSS risk profili ve canlı PostGIS + SignalR izleme</em></p>
</div>

---

## Genel Bakış

**Sondaj Hafızası**, petrol ve doğal gaz sondaj operasyonlarında tekrar eden **NPT (Non-Productive Time — Planlanmamış Duruş Süresi)** olaylarını (*kayıp sirkülasyon, boru sıkışması, kuyu duvarı göçmesi, gaz gelişi/kick*) günlük sondaj raporlarından (DDR) çıkarıp **PostGIS 3B (`LINESTRING ZM` / `POINT ZM`)** uzayına yerleştiren, tamamen **kurum içi (*on-premise*)** çalışabilen açık kaynaklı bir CBS veri altyapısı ve karar destek sistemidir.

- Yeni bir kuyu planlandığında, komşu (*offset*) kuyulardaki geçmiş olayları **yanal mesafe**, **düşey TVDSS penceresi** ve **formasyon** bazında milisaniyeler içinde analiz eder.
- Üçüncü parti bulut bağımlılığı olmadan mevcut **Oracle** ve **MS SQL Server** kurumsal veritabanlarıyla entegre olur.
- Ayrıntılı teknik tasarım ve jeodezik kararlar için: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**

---

## Canlı Demo (75 sn)

https://github.com/user-attachments/assets/1428b6d4-cd2a-4de2-8a61-caa4d2ee35a1

> **75 saniyelik uçtan uca akış:** Gabar TUREF TM42 (`EPSG:5258`) · Plan A vs riskten kaçınan Plan B (`302,3 sa → 0,0 sa`) · Anizotropik 3B GiST koridoru · Ham Türkçe DDR kanıtı, GeoServer WMS Isı Haritası & Uydu · Trakya TM27 & Equinor Volve (WITSML 1.4.1) · ED50→TUREF doğrulaması & Oracle 23ai / MS SQL (`tds_fdw`) federasyonu · RabbitMQ + SignalR canlı `+50 m` lookahead uyarısı.

---

## Sistem Mimarisi

```mermaid
flowchart LR
    subgraph Sources["Veri Kaynakları"]
        V["Equinor Volve (WITSML 1.4.1)"]
        TR["Türkiye Kara Sahaları (Türkçe DDR — Sentetik)"]
        ORA["Oracle Free 23ai (WELL_MASTER)"]
        MSS["SQL Server / Edge (RigDailyCosts)"]
    end

    subgraph ETL["Python 3.12 ETL"]
        ADP["Adaptör Katmanı + Kalite Kapıları"]
        MC["Minimum Curvature + pyproj CRS"]
        NLP["IADC & TR/EN DDR Çıkarıcı"]
        ADP --> MC --> NLP
    end

    subgraph DB["PostgreSQL 16 + PostGIS 3.7"]
        CORE["core (LINESTRING ZM, ST_LocateAlong, 3B GiST)"]
        FED["federation (tds_fdw + Oracle Sync)"]
        DBA["RLS + pgBackRest + Partitioning"]
    end

    subgraph Serving["Yayın & Uygulama"]
        GS["GeoServer 2.28 (WMS / WFS / Heatmap)"]
        API[".NET 8 Web API"]
        WEB["Web CBS Arayüzü (Nginx Proxy)"]
    end

    subgraph Realtime["Canlı Uyarı — Opsiyonel Faz 3"]
        RMQ["RabbitMQ (Topic)"]
        WRK[".NET Worker + SignalR"]
        RMQ --> WRK
    end

    V --> ADP
    TR --> ADP
    NLP --> CORE
    ORA -. "oracledb" .-> FED
    MSS -. "tds_fdw" .-> FED
    CORE --> GS --> WEB
    CORE --> API --> WEB
    FED --> API
    WRK <--> CORE
    WRK -. "SignalR" .-> WEB
```

---

## Öne Çıkan Mühendislik Kararları

| Alan | Uygulanan Çözüm |
| :--- | :--- |
| **3B Kuyu Modeli** | `LINESTRING ZM` (`X = Easting`, `Y = Northing`, `Z = -TVDSS`, `M = MD`). Farklı rakımlı kara kuleleri deniz seviyesi kotunda (`TVDSS`) hizalanır; DDR derinlikleri `ST_LocateAlong` ile 3B noktaya dönüşür. |
| **Anizotropik 3B Arama** | `gist_geometry_ops_nd` n-boyutlu indeksiyle `ST_3DDWithin` kaba elemesi + ayrı yanal (`ST_Distance`) ve düşey (`ABS(ΔZ)`) mühendislik filtresi. |
| **Türkiye Çoklu TUREF CRS** | Tek dilim yerine havza bazlı 3° TM dilimleri: Trakya `EPSG:5253` (TM27), Adıyaman `EPSG:5257` (TM39), Batman/Gabar `EPSG:5258` (TM42), Volve `EPSG:25831`. Ham ED50 koordinatları ve kaynak SRID korunur. |
| **Kurumsal DBA & Güvenlik** | Bölge bazlı **Row-Level Security (RLS)**, **pgBackRest** tam/WAL yedekleme, `PARTITION BY RANGE` zaman serisi + **BRIN** indeks. |
| **Çoklu RDBMS Federasyonu** | PostgreSQL içinden `tds_fdw` ile canlı MS SQL Server sorgulama + Python `oracledb` Thin Mode ile Oracle 23ai senkronizasyonu. |
| **Coğrafi Yayın Otomasyonu** | GeoServer workspace, PostGIS DataStore, 4 katman (`v_gs_*` tek-SRID görünümleri), parametreli SQL View ve 4 SLD stili (`vec:Heatmap` dahil) REST API ile tek komutla yayınlanır. |

---

## Doğrulama ve Canlı Benchmark Sonuçları

Tüm metrikler Docker (PostgreSQL 16 + PostGIS 3.7 + GeoServer 2.28 + .NET 8 + Oracle 23ai + SQL Edge + RabbitMQ) üzerinde canlı ölçülmüştür:

| Test / Metrik | Ölçülen Sonuç | Kanıt / Detay |
| :--- | :---: | :--- |
| **3B GiST İndeks (500.000 `POINT ZM`)** | **77.34 ms → 1.22 ms (63.2×)** | `Seq Scan` vs `gist_geometry_ops_nd` ([benchmark raporu](docs/benchmarks/postgis_3d_benchmark.md)) |
| Minimum Curvature (Analitik Çeyrek Çember) | **< 0.0001 m** | Bağımsız $R = 2L/\pi$ teorik doğrulaması (`pytest`) |
| WITSML 1.4.1 Referans Kuyu (`15/9-F-12`) | **MAE < 0.01 m** | 9 istasyon XML ayrıştırma + 3B referans kıyaslaması |
| Türkçe & İngilizce DDR Olay Çıkarıcı | **Precision / Recall / F1 = 1.00** | 16 etiketli pozitif/negatif test satırı (`TP=13, FP=0, FN=0`) |
| ED50 → TUREF Dönüşüm Sapması (TR) | **0.477 – 0.478 m** | `23038→5258` (Gabar), `23037→5258` (Batman), `23037→5257` (Adıyaman) |
| ED50 → ETRS89 Dönüşüm Sapması (Volve) | **3.335 m** | `23031→25831` iki PROJ pipeline kıyaslaması |
| Satır Bazlı Güvenlik (RLS) | **Doğrulandı** | `role_merkez_muhendis` (4 bölge), `role_batman_bolge` (2), `role_adiyaman_bolge` (1) |
| `pgBackRest 2.60.1` Tam Yedekleme | **39.1 MB → 4.9 MB (1.6 sn)** | `stanza: sondaj_cluster`, `status: ok` |
| GeoServer WMS Isı Haritası (`vec:Heatmap`) | **HTTP 200 (`image/png`)** | Nginx proxy (`/geoserver/sondaj/wms`) üzerinden sıfır CORS |
| Oracle 23ai + SQL Server (`tds_fdw`) | **HTTP 200 (3 DB Birleşik)** | `/api/federation/npt-cost` üzerinden PostGIS + MSSQL + Oracle maliyet raporu |
| Faz 3 Canlı Uyarı (RabbitMQ + SignalR) | **32 log · 3 canlı uyarı** | `15/9-F-12` replay akışında `+50 m` lookahead ile komşu `15/9-F-1` riskleri yakalandı |

---

## Hızlı Başlangıç

### Gereksinimler
- Docker Engine / Docker Desktop (Faz 1 & 2 için **4 GB RAM**, tüm profiller için **8 GB RAM**)
- Multi-arch uyumlu: **Apple Silicon (arm64)** ve **Linux/Windows (x86_64)** üzerinde ek emülasyon gerekmeden çalışır.

### 1. Çekirdek Sistemi Başlat (Faz 1 & 2)

```bash
# Ortam dosyasını oluştur ve PostGIS, GeoServer, .NET 8 API, Web servislerini başlat
make up

# Sentetik Türkiye sahaları + örnek Volve WITSML verilerini üret ve PostGIS'e yükle
make etl

# GeoServer workspace, katmanlar, parametreli SQL View ve SLD stillerini yayınla
make geoserver-init

# Birim testlerini ve 500k olaylık 3B GiST indeks benchmarkını çalıştır
make test
make benchmark
```

### 2. İsteğe Bağlı Profiller

```bash
# Oracle Free 23ai + SQL Server (tds_fdw) federasyonu
make up-federation
make federation-init

# Faz 3: RabbitMQ + .NET SignalR canlı kule uyarı akışı
make up-realtime
make replay

# pgBackRest tam yedek alma ve doğrulama
make backup
```

### Servis Adresleri

| Servis | Adres | Not |
| :--- | :--- | :--- |
| **Web CBS Arayüzü** | `http://localhost:3000` | Harita, 3B arama koridoru, TVDSS risk profili, DDR kanıtları |
| **.NET 8 OpenAPI / Swagger** | `http://localhost:5050/swagger` | Tüm REST ve GeoJSON uç noktaları |
| **GeoServer (WMS / WFS)** | `http://localhost:8080/geoserver` | `sondaj` workspace katmanları ve SLD stilleri |
| **PostGIS (Dış Port)** | `localhost:5433` | DB: `sondaj_db`, yerel 5432 ile çakışmaz |
| **RabbitMQ Yönetim** *(Faz 3)* | `http://localhost:15672` | `drilling.topic` exchange ve `alerts.drilling` kuyruğu |

---

## Temel REST API Uç Noktaları

| Metot | Uç Nokta | Açıklama |
| :---: | :--- | :--- |
| `GET` | `/api/health` | PostGIS sürümü, kuyu ve 3B olay sayısı sağlık kontrolü |
| `GET` | `/api/fields` | Sahalar, analiz SRID kodları, RLS bölge kodu ve özet NPT |
| `GET` | `/api/fields/{fieldId}/wells` | Sahadaki kuyular ve 2B yörünge izdüşümleri (GeoJSON) |
| `GET` | `/api/plans?fieldId={id}` | Planlanan kuyular |
| `POST` | `/api/plans` | Yeni sapma istasyonlarından Minimum Curvature ile 3B `LINESTRING ZM` plan oluşturur |
| `DELETE` | `/api/plans/{planId}` | Planlanan kuyuyu veritabanından siler |
| `GET` | `/api/plans/{planId}/risk-report?hRadius=1500&vWindow=75` | Derinlik dilimi ve formasyon bazlı 3B NPT risk raporu |
| `GET` | `/api/plans/{planId}/risk-events.geojson` | Eşleşen komşu risk olayları ve ham DDR kanıtları (GeoJSON) |
| `GET` | `/api/audit/crs-verifications` | ED50 → TUREF / ETRS89 dönüşüm sapma kayıtları |
| `GET` | `/api/federation/npt-cost` | PostGIS + MS SQL Server (`tds_fdw`) + Oracle birleşik tahmini NPT maliyeti |

---

## Proje Dizin Yapısı

```text
sondaj-hafizasi/
├── .github/workflows/ci.yml        # Otomatik CI: pytest, pyproj CRS, XML/SLD, JS, .NET 8 build
├── docker-compose.yml              # Profilli servis tanımı (core / etl / federation / realtime)
├── Makefile                        # Tek komutluk kurulum, ETL, GeoServer, test ve benchmark
├── db/
│   ├── migrations/                 # 001–008: 3B PostGIS şemaları, risk fonksiyonları, RLS, FDW, views
│   └── seed/                       # Oracle WELL_MASTER ve MS SQL Server RigDailyCosts seed
├── docker/
│   ├── postgis/                    # Multi-arch postgres:16-bookworm + PostGIS + tds_fdw + pgBackRest
│   ├── geoserver/                  # REST API bootstrap betiği ve 4 SLD stili (vec:Heatmap dahil)
│   ├── etl/ · api/ · worker/ · web/# Servis Dockerfile'ları ve CORS-free Nginx reverse proxy
├── etl/
│   ├── src/adapters/               # Volve WITSML, Türkçe DDR ve Oracle Thin Mode adaptörleri
│   ├── src/geo/                    # Minimum Curvature 3B hesabı ve TUREF/ED50 CRS yöneticisi
│   ├── src/nlp/                    # IADC kodları ve deterministik TR/EN DDR olay çıkarıcı
│   ├── src/quality/                # ETL veri kalite kapıları (MD, DLS, bounding box)
│   └── tests/                      # Birim, analitik çeyrek çember ve F1 doğrulama testleri
├── scripts/                        # Sentetik TR veri üreteci, 500k benchmark, MSSQL seed, replay
├── src/
│   ├── SondajHafizasi.Api/         # .NET 8 Minimal API (Dapper + Npgsql + MinimumCurvature)
│   ├── SondajHafizasi.Worker/      # Faz 3 RabbitMQ tüketici + SignalR canlı uyarı hub'ı
│   └── web/                        # Sıfır-build CBS web arayüzü (Leaflet + SignalR + özel logo)
└── docs/
    ├── ARCHITECTURE.md             # Detaylı teknik tasarım ve jeodezik mimari belgesi
    └── benchmarks/                 # Canlı ölçülen 500k 3B GiST EXPLAIN ANALYZE raporu
```

---

## Veri ve Sorumluluk Bildirimi

- **Equinor Volve** örnekleri açık veri standardı WITSML 1.4.1 formatındadır (`is_synthetic = false`).
- **Türkiye kara sahaları** (Gabar, Batman, Adıyaman, Trakya) ve Türkçe DDR metinleri eğitim ve portföy geliştirme amaçlı üretilmiş **%100 sentetik** verilerdir (`is_synthetic = true`). Herhangi bir kurumun (TPIC, TPAO, Tüpraş vb.) resmî veya gizli saha verisini içermez.
