# Sondaj Hafızası (3B CBS Tabanlı Sondaj Risk ve Kurumsal Hafıza Sistemi)

> **Proje Türü:** Uçtan Uca Mekânsal Veri Mühendisliği, Kurumsal CBS Veritabanı Yönetimi ve Karar Destek Prototipi
> **Hedef Sektör & Kurum Profili:** Kara Sondajı & Kuyu Hizmetleri (TPIC / TPAO operasyon modeli)
> **Durum:** Revize Edilmiş Mimari & Uygulama Dokümantasyonu (v2.0 — Fazlı Kapsam, Sayısal Doğrulama ve Türkiye/TUREF Odaklı)

---

## İçindekiler

1. [Proje Özeti ve Doğru Konumlandırma](#1-proje-özeti-ve-doğru-konumlandırma)
2. [İlan Nitelikleri ve Teknoloji Eşleme Matrisi](#2-i̇lan-nitelikleri-ve-teknoloji-eşleme-matrisi)
3. [Fazlı Yol Haritası ve Kapsam Yönetimi](#3-fazlı-yol-haritası-ve-kapsam-yönetimi)
4. [Sistem Mimarisi ve Proje Dizin Yapısı](#4-sistem-mimarisi-ve-proje-dizin-yapısı)
5. [Veri Stratejisi, CRS/Projeksiyon ve Türkiye Bağlantısı](#5-veri-stratejisi-crsprojeksiyon-ve-türkiye-bağlantısı)
6. [Matematiksel ve Mekânsal Temel (3B Kuyu Yolu ve PostGIS)](#6-matematiksel-ve-mekânsal-temel-3b-kuyu-yolu-ve-postgis)
7. [Veritabanı Tasarımı ve Kurumsal DBA Pratikleri](#7-veritabanı-tasarımı-ve-kurumsal-dba-pratikleri)
8. [Python ETL ve Türkçe/İngilizce DDR Ayrıştırma Hattı](#8-python-etl-ve-türkçei̇ngilizce-ddr-ayrıştırma-hattı)
9. [GeoServer Kurulumu, Katmanlar ve SLD Stilleri](#9-geoserver-kurulumu-katmanlar-ve-sld-stilleri)
10. [.NET API ve İsteğe Bağlı Faz 3 (RabbitMQ + SignalR)](#10-net-api-ve-i̇steğe-bağlı-faz-3-rabbitmq--signalr)
11. [Doğrulama, Ölçüm ve Benchmark Planı](#11-doğrulama-ölçüm-ve-benchmark-planı)
12. [Uçtan Uca Docker &amp; Docker Compose Altyapısı](#12-uçtan-uca-docker--docker-compose-altyapısı)
13. [Kurulum, Çalıştırma ve Doğrulama Komutları](#13-kurulum-çalıştırma-ve-doğrulama-komutları)
14. [5 Dakikalık Mülakat Demo Senaryosu ve Zor Sorular](#14-5-dakikalık-mülakat-demo-senaryosu-ve-zor-sorular)

---

## 1. Proje Özeti ve Doğru Konumlandırma

### 1.1. Çözdüğü İş Problemi

Kara sondajı operasyonlarında (Batman, Adıyaman, Şırnak/Gabar, Trakya gibi sahalarda) en yüksek maliyet kalemlerinden biri **NPT (Non-Productive Time — Planlanmamış Duruş Süresi)** kaynaklı kayıplardır:

- Kayıp sirkülasyon (*lost circulation*)
- Boru sıkışması (*stuck pipe*)
- Kuyu duvarı göçmesi / daralma (*wellbore instability / tight hole*)
- Gaz gelişi / basınç anomalisi (*kick / gas influx*)
- Çamur ağırlığı ve kuyu kontrolü kaynaklı beklemeler

Bu olayların büyük bölümü **aynı jeolojik formasyonda, aynı derinlik aralığında ve komşu (offset) kuyularda** tekrar eder. Ancak bu saha tecrübesi yıllar boyunca biriken **Günlük Sondaj Raporlarının (DDR — Daily Drilling Reports)** serbest metin alanlarında, PDF ve Excel dosyalarında dağınık biçimde kalır. Yeni bir kuyu planlanırken mühendisler geçmiş raporları manuel taramak zorunda kalır; kıdemli personel ayrıldığında kurumsal hafıza kaybolur.

### 1.2. Tek Cümlelik Çözüm

Geçmiş kuyuların 3B yörüngelerini (`LINESTRING ZM`) ve günlük sondaj raporlarındaki NPT olaylarını **gerçek 3B yeraltı koordinatlarına** dönüştüren; yeni bir kuyu planlandığında komşu kuyulardaki riskleri **yanal mesafe, düşey derinlik (TVD) penceresi ve formasyon** bazında otomatik raporlayan, açık kaynaklı ve kurum içi (on-premise) çalışabilen **CBS merkezli sondaj hafızası**.

### 1.3. Özgünlük İddiasının Doğru Çerçevesi

> **Önemli Konumlandırma Kuralı:** Bu proje "dünyada ilk kez yapılan bir analiz" iddiası taşımaz. Offset kuyu analizi büyük ticari paketlerde (SLB, Halliburton, Corva vb.) mevcuttur.

Bu projenin gerçek değer önerisi şunlardır:

1. **Veri Egemenliği (On-Premise / Air-Gapped Uyumlu):** Tüm veri işleme, depolama ve yayınlama tamamen kurum içi sunucularda, açık kaynak teknolojilerle çalışır; stratejik kuyu ve formasyon verisi üçüncü parti bulutlara çıkmaz.
2. **CBS Veritabanı Merkezli 3B Model:** Mekânsal zekâ uygulama koduna değil doğrudan **PostgreSQL + PostGIS** çekirdeğine (`LINESTRING ZM`, `ST_LocateAlong`, n-boyutlu `gist_geometry_ops_nd` indeksi) gömülüdür.
3. **Çoklu Kurumsal Veritabanı Entegrasyonu:** Mevcut Oracle / SQL Server sistemlerini sökmeden Foreign Data Wrapper (`oracle_fdw`, `tds_fdw`) veya kontrollü federasyon katmanıyla birleştirir.
4. **Türkiye Saha Gerçeklerine ve Türkçe DDR'a Uyum:** ED50 → TUREF (3° TM dilimleri) dönüşüm doğruluğunu yönetir ve adaptör mimarisiyle hem uluslararası WITSML hem de Türkçe kara sondajı raporlarını işler.

---

## 2. İlan Nitelikleri ve Teknoloji Eşleme Matrisi

Proje, bir **CBS / Mekânsal Veritabanı Uzmanı ve Backend Geliştirici** profilinin tüm teknik gereksinimlerini gerçek ve ölçülebilir görevlerle karşılamak üzere tasarlanmıştır:

| İlan / Yetkinlik Alanı                 | Kullanılan Teknoloji                                                | Projedeki Gerçek Görevi                                                                                                          |  Faz  |
| :--------------------------------------- | :------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------- | :---: |
| **PostgreSQL + PostGIS** (Merkez)  | PostgreSQL 16 + PostGIS 3.4                                          | `LINESTRING ZM` (M = MD), `ST_LocateAlong`, `ST_3DDWithin`, `gist_geometry_ops_nd`, RLS, Partitioning, `EXPLAIN ANALYZE` | Faz 1 |
| **İleri SQL & Veri Modelleme**    | SQL / PL/pgSQL                                                       | Risk analiz fonksiyonları, pencere fonksiyonları, veri kalite kuralları, zamansal/derinlik eşlemeleri                          | Faz 1 |
| **Python & Veri Mühendisliği**   | Python 3.12 (`pyproj`, `psycopg`, `lxml`, `pydantic`)        | WITSML + Türkçe DDR ayrıştırma, Minimum Eğrilik hesabı, CRS dönüşümü, kalite kapıları, benchmark betikleri           | Faz 1 |
| **Oracle / SQL Server (RDBMS)**    | Oracle Free 23ai + MS SQL Server 2022 + `tds_fdw` / `oracle_fdw` | Kurumsal kuyu ana verisi (Oracle) ve kule/bakım maliyet verisinin (MSSQL) PostGIS'e federasyonu                                   | Faz 1 |
| **Veritabanı Yönetimi (DBA)**    | `pgBackRest`, RLS, Partitioning                                    | WAL arşivleme + PITR yedekleme, bölge müdürlüğü bazlı satır güvenliği (RLS), indeks bakımı                            | Faz 1 |
| **Coğrafi Veri Sunucusu**         | GeoServer 2.28 (Kartoza)                                             | WMS, WFS, Vektör Tile (MVT), parametreli SQL View, SLD ısı haritası ve olay stilleri, REST API otomasyonu                      | Faz 2 |
| **Uygulama & API Katmanı**        | .NET 8 LTS (ASP.NET Core, Npgsql, Dapper)                            | Kuyu planı yükleme, risk raporu JSON/GeoJSON API, harita arayüzü entegrasyonu                                                  | Faz 2 |
| **Mesaj Kuyruğu & Canlı Akış** | RabbitMQ + .NET Worker + SignalR                                     | *(İsteğe Bağlı)* Çok kuleden gelen gerçek zamanlı akışta matkap risk bölgesine yaklaşınca anlık uyarı              | Faz 3 |

---

## 3. Fazlı Yol Haritası ve Kapsam Yönetimi

Büyük projelerin en büyük riski yarım kalmasıdır. Bu nedenle geliştirme kesin sınırlarla **3 faza** ayrılmıştır. **Faz 1 + Faz 2 eksiksiz, test edilmiş ve ölçülmüş biçimde bittiğinde proje mülakata ve portföye tamamen hazırdır.** Faz 3 yalnızca ilk iki faz cilalandıktan sonra eklenir.

```mermaid
flowchart LR
    F1["Faz 1: Çekirdek Veri & 3B PostGIS (Zorunlu)"] --> F2["Faz 2: GeoServer & .NET API (Zorunlu)"]
    F2 --> F3["Faz 3: RabbitMQ + Canlı Uyarı (Opsiyonel Bonus)"]
```

### Faz 1 — Çekirdek Veri Altyapısı ve 3B Analiz (Tahmini: 2–3 Hafta)

- [ ] Docker ile PostgreSQL/PostGIS + Oracle/MSSQL (federasyon profili) ayağa kaldırma.
- [ ] `core` ve `federation` şemaları, 3B GiST indeksler, RLS politikaları ve `pgBackRest` kurulumu.
- [ ] Equinor Volve WITSML (en az 5–10 kuyu) + sentetik Türkiye/Türkçe DDR veri setinin hazırlanması.
- [ ] Python ETL: Minimum Eğrilik hesabı, ED50 → ETRS89/TUREF dönüşümü, olay çıkarımı, kalite kapıları.
- [ ] Çekirdek SQL risk raporu fonksiyonu (`core.analyze_planned_well_risk`).
- [ ] 4 sayısal doğrulama ve benchmark testinin çalıştırılıp sonuçların raporlanması.

**Faz 1 Bitti Tanımı (DoD):** Tek komutla veritabanı kurulur, ETL hatasız çalışır, örnek planlanan kuyu için SQL risk raporu < 100 ms içinde döner, doğrulama metrikleri dokümana işlenir.

### Faz 2 — Coğrafi Yayın ve API Katmanı (Tahmini: 1–2 Hafta)

- [ ] GeoServer kurulumu ve Python REST betiğiyle otomatik katman/stil (SLD) yayınlama.
- [ ] .NET 8 Web API: plan yükleme, risk raporu, olay listeleme ve GeoJSON uç noktaları.
- [ ] Hafif web arayüzü (MapLibre GL JS veya Leaflet + 2B harita + derinlik/TVD risk profili grafiği).
- [ ] 3 dakikalık ekran kaydı demo videosu ve eksiksiz `README.md`.

**Faz 2 Bitti Tanımı (DoD):** `docker compose up -d` sonrası tarayıcıdan harita açılır, GeoServer WMS/WFS katmanları görünür, yeni kuyu planı yüklenip risk raporu ve harita vurgusu alınır.

### Faz 3 — Gerçek Zamanlı Sondaj Uyarı Akışı *(Opsiyonel — Bonus)* (Tahmini: 1 Hafta)

- [ ] `--profile realtime` ile RabbitMQ + Volve gerçek zamanlı log yeniden oynatıcı (replayer).
- [ ] .NET Background Worker (`rig.{rigId}.realtime` tüketicisi → PostGIS 3B yaklaşım kontrolü → `alerts.drilling`).
- [ ] SignalR üzerinden arayüze düşen canlı "50 m içinde geçmiş kayıp sirkülasyon" uyarısı.

---

## 4. Sistem Mimarisi ve Proje Dizin Yapısı

### 4.1. Mantıksal Mimari

```mermaid
flowchart TB
    subgraph Sources["Veri Kaynakları"]
        V["Equinor Volve (WITSML XML / DDR)"]
        TR["Sentetik Türkiye Sahaları (Türkçe DDR CSV/JSON)"]
        ORA["Oracle Free 23ai (Kurumsal Kuyu Ana Verisi)"]
        MSS["MS SQL Server 2022 (Kule Maliyet & Bakım)"]
    end

    subgraph ETL["Python ETL & Kalite Katmanı"]
        ADP["Adaptör Katmanı (VolveAdapter / TpicTrAdapter)"]
        MC["Minimum Eğrilik & CRS Dönüşümü (pyproj)"]
        NLP["Olay Çıkarıcı (IADC + Kural Motoru)"]
        QA["Veri Kalite Kapıları (DLS, MD, Geometri)"]
        ADP --> MC --> NLP --> QA
    end

    subgraph DB["PostgreSQL 16 + PostGIS 3.4 (Merkez)"]
        CORE["core şeması (LINESTRING ZM, Events, Formations)"]
        FED["federation şeması (tds_fdw / oracle_fdw)"]
        DBA["gist_geometry_ops_nd + RLS + pgBackRest"]
    end

    subgraph Serving["Yayın & Uygulama (Faz 2)"]
        GS["GeoServer (WMS / WFS / MVT / SQL View)"]
        API[".NET 8 API (Risk Raporu & Planlama)"]
        UI["Web Harita & Risk Profili Arayüzü"]
    end

    subgraph Realtime["Canlı Akış — Faz 3 (Opsiyonel)"]
        REP["Volve Replayer"]
        RMQ["RabbitMQ (Topic Exchange)"]
        WRK[".NET Realtime Worker + SignalR"]
        REP --> RMQ --> WRK
    end

    V --> ADP
    TR --> ADP
    QA --> CORE
    ORA -. "FDW / Sync" .-> FED
    MSS -. "tds_fdw" .-> FED
    CORE --> GS
    CORE --> API
    FED --> API
    GS --> UI
    API --> UI
    WRK <--> CORE
    WRK --> UI
```

### 4.2. Önerilen Proje Dizin Yapısı

```text
sondaj-hafizasi/
├── .env.example                       # Ortam değişkenleri şablonu (şifreler buraya)
├── Makefile                           # Tek komutluk kurulum, ETL, test ve benchmark hedefleri
├── docker-compose.yml                 # Profilli (core / federation / realtime) servis tanımı
├── README.md                          # Proje vitrini, mimari özet ve benchmark sonuçları
├── docs/
│   ├── SONDAJ_HAFIZASI_PROJE_DOKUMANTASYONU.md
│   ├── crs_transformation_report.md   # ED50 -> ETRS89/TUREF hata analizi raporu
│   └── benchmarks/                    # EXPLAIN ANALYZE çıktıları ve doğrulama tabloları
├── docker/
│   ├── postgis/
│   │   ├── Dockerfile                 # PostGIS 16-3.4 + tds_fdw + pgBackRest
│   │   ├── pgbackrest.conf            # Yedekleme ve WAL arşivleme konfigürasyonu
│   │   └── postgresql.conf            # Bellek, WAL ve mekânsal sorgu ayarları
│   ├── etl/
│   │   └── Dockerfile                 # Python 3.12 + pyproj + psycopg + lxml
│   ├── api/
│   │   └── Dockerfile                 # .NET 8 multi-stage build
│   └── geoserver/
│       ├── styles/                    # SLD dosyaları (npt_events.sld, trajectories.sld, heatmap.sld)
│       └── bootstrap_geoserver.py     # REST API ile otomatik workspace/layer/style yayını
├── db/
│   ├── migrations/
│   │   ├── 001_extensions_and_schemas.sql
│   │   ├── 002_core_tables.sql
│   │   ├── 003_indexes_and_constraints.sql
│   │   ├── 004_risk_analysis_functions.sql
│   │   ├── 005_rls_security.sql
│   │   ├── 006_federation_fdw.sql
│   │   └── 007_telemetry_partitions.sql
│   └── seed/
│       ├── oracle_init.sql            # Oracle kuyu ana veri örnek tabloları
│       └── mssql_init.sql             # SQL Server kule günlük maliyet / bakım tabloları
├── data/
│   ├── raw/
│   │   ├── volve/                     # Equinor Volve açık veri seti (gitignore'da)
│   │   └── turkey_synthetic/          # Açıkça "SENTETİK" etiketli Güneydoğu TR verisi
│   └── sample/                        # Repo içinde küçük, hemen çalışır test örneği (<5 MB)
├── etl/
│   ├── pyproject.toml
│   ├── src/
│   │   ├── config.py
│   │   ├── adapters/
│   │   │   ├── base.py                # Ortak WellDataAdapter arayüzü
│   │   │   ├── volve_witsml.py        # Volve WITSML XML + DDR okuyucu
│   │   │   └── tpic_turkish_ddr.py    # Türkçe DDR adaptörü (sentetik & gerçek şablon)
│   │   ├── geo/
│   │   │   ├── minimum_curvature.py   # 3B sapma + DLS hesabı
│   │   │   └── crs_manager.py         # Çoklu SRID + ED50 -> TUREF/ETRS89 yönetimi
│   │   ├── nlp/
│   │   │   ├── iadc_codes.py          # IADC standart NPT sınıflandırma sözlüğü
│   │   │   └── ddr_event_extractor.py # Türkçe + İngilizce kural tabanlı olay çıkarıcı
│   │   ├── quality/
│   │   │   └── checks.py              # Veri kalite kapıları
│   │   └── loader.py                  # PostGIS bulk loader + ST_LocateAlong tetikleyici
│   └── tests/
│       ├── test_minimum_curvature.py  # Volve referans doğrulama testi
│       ├── test_crs_accuracy.py       # Datum dönüşüm sapma testi
│       └── test_ddr_extractor.py      # Precision/Recall/F1 ölçümü
├── src/
│   ├── SondajHafizasi.Api/            # .NET 8 Web API (Faz 2)
│   ├── SondajHafizasi.Worker/         # .NET 8 RabbitMQ + SignalR Worker (Faz 3 - Opsiyonel)
│   └── web/                           # Statik MapLibre/Leaflet + Plotly derinlik arayüzü
└── scripts/
    ├── generate_turkey_synthetic.py   # Gerçekçi sentetik Güneydoğu TR sahası + Türkçe DDR üreticisi
    ├── run_benchmarks.py              # 500k olay üreterek 3B GiST EXPLAIN ANALYZE ölçer
    └── volve_replayer.py              # (Faz 3) Gerçek zamanlı sondaj verisini RabbitMQ'ya basar
```

---

## 5. Veri Stratejisi, CRS/Projeksiyon ve Türkiye Bağlantısı

### 5.1. Çift Veri Seti Stratejisi (Dürüstlük İlkesi)

Proje iki tamamlayıcı veri seti ile çalışır ve aralarındaki fark her ekranda ve tablo sütununda (`is_synthetic BOOLEAN`) açıkça belirtilir:

| Özellik                | 1. Equinor Volve Veri Seti (Gerçek)                                                 | 2. Türkiye Güneydoğu Kara Sahası (Sentetik)                                                               |
| :---------------------- | :----------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------ |
| **Amaç**         | Gerçek sondaj mühendisliği verisiyle algoritmayı ve sapma hesabını doğrulamak | TPIC/TPAO kara sondajı senaryosunu, TUREF dilimlerini ve **Türkçe DDR** ayrıştırmayı kanıtlamak |
| **Coğrafya**     | Kuzey Denizi (Norveç, Blok 15/9 — Deniz)                                           | Batman, Adıyaman, Şırnak/Gabar bölgesi (Kara — sentetik kuyu koordinatları)                             |
| **Kaynak Format** | WITSML XML (`trajectory`, `wellbore`), DDR PDF/XML, gerçek zamanlı CSV         | CSV/JSON sapma tabloları + **Türkçe serbest metin DDR**                                              |
| **Kaynak CRS**    | `EPSG:23031` (ED50 / UTM Zone 31N)                                                 | `EPSG:23037` / `EPSG:23038` (ED50 / UTM 37N–38N, eski pafta/ruhsat verisi)                               |
| **Analiz CRS**    | `EPSG:25831` (ETRS89 / UTM Zone 31N)                                               | `EPSG:5257` (TUREF / TM39 — Adıyaman) ve `EPSG:5258` (TUREF / TM42 — Batman/Gabar)                     |
| **Etiketleme**    | `is_synthetic = false`                                                             | `is_synthetic = true` *(UI ve raporlarda "Sentetik Test Verisi" rozeti)*                                  |

> **Mühendislik Uyarısı:** Equinor Volve verisi indirildiğinde kuyu başı ve yörünge başlıklarındaki CRS etiketleri (`ED50 / UTM 31N`, `EPSG:23031`) dosya başlıklarından doğrudan doğrulanır. Sentetik Türkiye verisinde gerçek bir TPAO/TPIC kuyu koordinatı veya gizli operasyonel veri **kesinlikle kullanılmaz**.

### 5.2. Türkiye Koordinat Sistemi (CRS) ve Çoklu Dilim Stratejisi

Türkiye yaklaşık **26° D – 45° D** boylamları arasında yer alır. Bu nedenle tüm Türkiye'yi tek bir 3° TM projeksiyonuna zorlamak kenarlarda ciddi ölçek bozulmasına yol açar.

|        EPSG Kodu        | Sistem Adı           | Orta Meridyen / Tip       | İlgili TPIC / TPAO Operasyon Bölgesi                  |
| :---------------------: | :-------------------- | :------------------------ | :------------------------------------------------------ |
|     **5252**     | TUREF (Geographic 2D) | GRS80 Elipsoid (Derece)   | Ülke geneli ortak katalog & depolama referansı        |
|     **5253**     | TUREF / TM27          | 27° Doğu (3° Dilim)    | Trakya Havzası (doğal gaz sahaları)                  |
|     **5254**     | TUREF / TM30          | 30° Doğu (3° Dilim)    | Batı Anadolu                                           |
|     **5255**     | TUREF / TM33          | 33° Doğu (3° Dilim)    | Orta Anadolu                                            |
|     **5256**     | TUREF / TM36          | 36° Doğu (3° Dilim)    | Orta-Doğu Anadolu / Çukurova                          |
|     **5257**     | TUREF / TM39          | 39° Doğu (3° Dilim)    | **Adıyaman** ve çevresi                         |
|     **5258**     | TUREF / TM42          | 42° Doğu (3° Dilim)    | **Batman, Diyarbakır doğusu, Şırnak / Gabar** |
|     **5259**     | TUREF / TM45          | 45° Doğu (3° Dilim)    | En doğu uç (Hakkâri / Van doğusu)                   |
| **23037 / 23038** | ED50 / UTM 37N & 38N  | 39° D / 45° D (6° UTM) | Eski arşiv kuyu & MAPEG ruhsat kaynak verisi           |

**Projede Uygulanan SRID Kuralı (Geri Dönüşü En Pahalı Karar):**

1. **Kaynak Asla Kaybedilmez:** Her kuyuda ham koordinat (`raw_x`, `raw_y`) ve kaynak SRID (`raw_srid`, örn. `23037` veya `23031`) değişmeden saklanır.
2. **Havza Bazlı Yerel Metrik Analiz SRID'i:** Her saha (`core.fields`) kendi doğru metrik analiz SRID'ini taşır (`analysis_srid`: Adıyaman için `5257`, Batman/Gabar için `5258`, Volve için `25831`). 3B `LINESTRING ZM` ve `POINT ZM` geometrileri metre hassasiyetinde mesafe hesabı için bu **yerel metrik SRID** ile hesaplanır ve aynı havza içindeki kuyular kendi yerel metrik sistemlerinde sorgulanır.
3. **Global Görselleştirme Sütunu:** Harita servisinde (GeoServer) tüm sahaları tek haritada gösterebilmek için 2B yüzey izdüşümü ayrıca `EPSG:4326` (veya Türkiye geneli `EPSG:5252`) olarak türetilir.
4. **ED50 → TUREF Datum Kayması:** ED50 ile TUREF (ITRF96) arasındaki dönüşüm bölgeye göre birkaç metre sapma gösterebilir. `pyproj` boru hattında kullanılan dönüşüm tanımı (`proj_pipeline_used`) ve tahmini hata payı (`crs_accuracy_m`) meta veri olarak veritabanına kaydedilir.

### 5.3. Düşey Referans (Z ve M Ekseni Standardı)

Sondaj verisinde en sık yapılan hata **MD**, **TVD** ve **TVDSS** kavramlarını karıştırmaktır:

- **MD (Measured Depth):** Kuyu boyunca borunun katettiği toplam yol uzunluğu (metre). PostGIS'te **M koordinatı** olarak saklanır.
- **RKB / KB (Rotary Kelly Bushing Elevation):** Kule döner masasının ortalama deniz seviyesinden (MSL) yüksekliği (metre; kara sahasında örn. Batman/Gabar'da +750 m ile +1.600 m arası, deniz platformunda örn. +50 m).
- **TVD (True Vertical Depth):** Kule masasından (RKB) aşağıya dik derinlik.
- **TVDSS (True Vertical Depth Subsea):** Deniz seviyesine göre gerçek düşey derinlik:
  $$
  \text{TVDSS} = \text{TVD} - \text{RKB}
  $$
- **PostGIS Z Koordinatı Konvansiyonu:** Jeoloji ve 3B CBS standardına uygun olarak yukarı pozitif kabul edilir; dolayısıyla yeraltı noktaları için:
  $$
  Z = -\text{TVDSS} = \text{RKB} - \text{TVD}
  $$

  Bu sayede iki farklı rakımdaki tepede kurulmuş iki kara kulesi (ör. Gabar'da 1.250 m ve 1.480 m rakımlı iki lokasyon) aynı yeraltı formasyonunu **aynı Z kotunda** keser. Eğer TVD doğrudan Z olarak kullanılsaydı, 230 metrelik rakım farkı yüzünden aynı formasyondaki komşu olay kaçırılırdı!

---

## 6. Matematiksel ve Mekânsal Temel (3B Kuyu Yolu ve PostGIS)

### 6.1. Minimum Eğrilik (Minimum Curvature) Yöntemi

Sapma istasyonları $(MD_1, I_1, A_1)$ ve $(MD_2, I_2, A_2)$ verildiğinde (açılar radyana çevrilmiş; $I$: eğim / *inclination*, $A$: azimut):

$$
\Delta MD = MD_2 - MD_1
$$

Köpek bacağı açısı (*dogleg angle*, $\beta$):

$$
\cos \beta = \cos(I_2 - I_1) - \sin(I_1)\sin(I_2)\big(1 - \cos(A_2 - A_1)\big)
$$

$$
\beta = \arccos\big(\text{clip}(\cos\beta, -1, 1)\big)
$$

Oran faktörü (*Ratio Factor*, $RF$):

$$
RF = \begin{cases} 1, & \text{eğer } \beta < 10^{-7} \\ \dfrac{2}{\beta} \tan\left(\dfrac{\beta}{2}\right), & \text{diğer durumlarda} \end{cases}
$$

İki istasyon arası artımlar (Kuzey $\Delta N$, Doğu $\Delta E$, Düşey $\Delta TVD$):

$$
\Delta N = \frac{\Delta MD}{2}\big(\sin I_1 \cos A_1 + \sin I_2 \cos A_2\big) \cdot RF
$$

$$
\Delta E = \frac{\Delta MD}{2}\big(\sin I_1 \sin A_1 + \sin I_2 \sin A_2\big) \cdot RF
$$

$$
\Delta TVD = \frac{\Delta MD}{2}\big(\cos I_1 + \cos I_2\big) \cdot RF
$$

Köpek bacağı şiddeti (*Dogleg Severity — DLS*, derece / 30 m):

$$
\text{DLS}_{30} = \frac{\beta_{\text{derece}}}{\Delta MD} \times 30
$$

> **Mühendislik Notu (Grid Convergence):** Sapma ölçümlerindeki azimut True North (veya Magnetic North) referanslıysa, projeksiyon eksenine (Grid North) geçerken meridyen yakınsaması (*grid convergence*, $\gamma$) düzeltmesi uygulanmalıdır: $A_{\text{grid}} = A_{\text{true}} - \gamma$. `pyproj.Proj.get_factors(lon, lat).meridian_convergence` ile hesaplanır ve kuyu başı meta verisinde saklanır.

### 6.2. PostGIS `LINESTRING ZM` ve `ST_LocateAlong` İnceliği

Her kuyu yörüngesi PostGIS'te 4 boyutlu `LINESTRING ZM (X Y Z M, ...)` olarak saklanır:

- `X` = Kuyu başı Easting + $\sum \Delta E$
- `Y` = Kuyu başı Northing + $\sum \Delta N$
- `Z` = $\text{RKB} - \sum \Delta TVD$ (yani $-\text{TVDSS}$)
- `M` = $MD$ (monoton artan ölçülen derinlik)

Günlük sondaj raporundan `"2.345 m'de kısmi kayıp sirkülasyon gözlendi"` satırı geldiğinde, 3B uzaydaki konumu tek bir PostGIS çağrısıyla interpolasyon yapılarak bulunur:

```sql
-- ST_LocateAlong M=2345 noktasında MultiPointZM döndürebilir;
-- ST_Dump ile saf PointZM çıkarılır.
SELECT (ST_Dump(ST_LocateAlong(t.geom_zm, 2345.0))).geom AS event_point_zm
FROM core.trajectories t
WHERE t.wellbore_id = 42;
```

### 6.3. Neden Sadece `ST_3DDWithin` Yetmez? (Anizotropik Arama Penceresi)

Sondaj risk analizinde yanal arama yarıçapı (ör. **1.000 m**) ile düşey derinlik penceresi (ör. **±50 m TVDSS**) birbirinden çok farklıdır:

- Sadece `ST_3DDWithin(e.geom_3d, p.geom_3d, 1000)` yazılırsa, yanal olarak 100 m uzakta ama **900 m yukarıdaki tamamen farklı bir formasyondaki** olay da eşleşir.
- **Doğru iki aşamalı PostGIS stratejisi:**
  1. **Aşama 1 (İndeksli Kaba Eleme):** `ST_3DDWithin(e.geom_3d, seg.pt_zm, p_horizontal_radius_m)` — `gist_geometry_ops_nd` 3B indeksini kullanarak milisaniyeler içinde aday kümesini daraltır.
  2. **Aşama 2 (Mühendislik Filtresi):** 2B yanal mesafe `ST_Distance(e.geom_3d, seg.pt_zm) <= p_horizontal_radius_m` **VE** düşey fark `ABS(ST_Z(e.geom_3d) - ST_Z(seg.pt_zm)) <= p_vertical_window_m` (veya aynı formasyon adı eşleşmesi).

---

## 7. Veritabanı Tasarımı ve Kurumsal DBA Pratikleri

### 7.1. Varlık-İlişki Diyagramı (ER Diagram)

```mermaid
erDiagram
    FIELDS ||--o{ WELLS : "barındırır"
    WELLS ||--o{ WELLBORES : "sahiptir"
    WELLBORES ||--o{ SURVEY_STATIONS : "ölçülür"
    WELLBORES ||--|| TRAJECTORIES : "oluşturur"
    WELLBORES ||--o{ FORMATION_TOPS : "keser"
    WELLBORES ||--o{ DRILLING_EVENTS : "yaşar"
    FIELDS ||--o{ PLANNED_WELLS : "planlanır"
    PLANNED_WELLS ||--o{ RISK_REPORTS : "üretir"

    FIELDS {
        serial field_id PK
        varchar field_code UK
        varchar name
        varchar region_code
        int analysis_srid
        boolean is_synthetic
    }
    WELLS {
        serial well_id PK
        int field_id FK
        varchar uwi UK
        varchar well_name
        varchar operator_name
        double rkb_elevation_m
        int raw_srid
        double raw_x
        double raw_y
        geometry surface_geom_4326
        boolean is_synthetic
    }
    WELLBORES {
        serial wellbore_id PK
        int well_id FK
        varchar wellbore_name
        varchar status
        double td_md_m
        date spud_date
        date completion_date
    }
    TRAJECTORIES {
        serial trajectory_id PK
        int wellbore_id FK
        int srid
        geometry geom_zm "LINESTRING ZM"
        geometry geom_2d_4326 "LINESTRING 4326"
        double max_dls_deg_30m
        timestamp calculated_at
    }
    DRILLING_EVENTS {
        bigserial event_id PK
        int wellbore_id FK
        date report_date
        double md_start_m
        double md_end_m
        double tvdss_m
        varchar iadc_code
        varchar event_type
        varchar severity
        double npt_hours
        varchar formation_name
        text raw_ddr_text
        varchar language_code
        geometry geom_3d "POINT ZM"
        boolean is_synthetic
    }
```

### 7.2. Çekirdek SQL DDL (`001` – `003`)

#### `db/migrations/001_extensions_and_schemas.sql`

```sql
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS btree_gist;
-- Faz 1 Federasyon profilinde aktif edilir:
-- CREATE EXTENSION IF NOT EXISTS tds_fdw;

CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS federation;
CREATE SCHEMA IF NOT EXISTS telemetry;
CREATE SCHEMA IF NOT EXISTS audit;
```

#### `db/migrations/002_core_tables.sql`

```sql
-- 1. Sahalar ve Bölgesel Metrik SRID Tanımları
CREATE TABLE core.fields (
    field_id        SERIAL PRIMARY KEY,
    field_code      VARCHAR(32) NOT NULL UNIQUE,
    name            VARCHAR(120) NOT NULL,
    country_code    CHAR(2) NOT NULL DEFAULT 'TR',
    region_code     VARCHAR(32) NOT NULL,        -- RLS için: 'BATMAN', 'ADIYAMAN', 'SIRNAK', 'VOLVE'
    analysis_srid   INTEGER NOT NULL,            -- Örn: 5258 (TM42), 5257 (TM39), 25831 (UTM31N)
    is_synthetic    BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Kuyular (Ham CRS ve Meta Veri Korunur)
CREATE TABLE core.wells (
    well_id             SERIAL PRIMARY KEY,
    field_id            INTEGER NOT NULL REFERENCES core.fields(field_id),
    uwi                 VARCHAR(64) NOT NULL UNIQUE,  -- Unique Well Identifier
    well_name           VARCHAR(120) NOT NULL,
    operator_name       VARCHAR(80) NOT NULL,         -- 'TPIC', 'TPAO', 'EQUINOR'
    rkb_elevation_m     DOUBLE PRECISION NOT NULL,    -- Kelly Bushing kotu (MSL metre)
    ground_elevation_m  DOUBLE PRECISION,
    raw_srid            INTEGER NOT NULL,             -- Kaynak SRID (örn. 23031, 23037, 23038)
    raw_x               DOUBLE PRECISION NOT NULL,
    raw_y               DOUBLE PRECISION NOT NULL,
    proj_pipeline_used  TEXT,                         -- Kullanılan PROJ dönüşüm zinciri
    crs_accuracy_m      DOUBLE PRECISION,             -- Tahmini dönüşüm hatası (m)
    grid_convergence_deg DOUBLE PRECISION DEFAULT 0.0,
    surface_geom_local  GEOMETRY(PointZ),             -- Kendi sahasının analysis_srid'inde
    surface_geom_4326   GEOMETRY(Point, 4326),        -- Harita yayını için global 2B nokta
    is_synthetic        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Kuyu Gövdeleri (Ana Kuyu & Sidetrack'ler)
CREATE TABLE core.wellbores (
    wellbore_id     SERIAL PRIMARY KEY,
    well_id         INTEGER NOT NULL REFERENCES core.wells(well_id) ON DELETE CASCADE,
    wellbore_name   VARCHAR(120) NOT NULL,
    is_sidetrack    BOOLEAN NOT NULL DEFAULT FALSE,
    status          VARCHAR(32) NOT NULL DEFAULT 'COMPLETED',
    td_md_m         DOUBLE PRECISION,
    spud_date       DATE,
    completion_date DATE,
    UNIQUE (well_id, wellbore_name)
);

-- 4. Ham Sapma İstasyonları (Survey Stations)
CREATE TABLE core.survey_stations (
    station_id      BIGSERIAL PRIMARY KEY,
    wellbore_id     INTEGER NOT NULL REFERENCES core.wellbores(wellbore_id) ON DELETE CASCADE,
    md_m            DOUBLE PRECISION NOT NULL CHECK (md_m >= 0),
    inclination_deg DOUBLE PRECISION NOT NULL CHECK (inclination_deg >= 0 AND inclination_deg <= 180),
    azimuth_deg     DOUBLE PRECISION NOT NULL CHECK (azimuth_deg >= 0 AND azimuth_deg <= 360),
    tvd_m           DOUBLE PRECISION,
    tvdss_m         DOUBLE PRECISION,
    north_offset_m  DOUBLE PRECISION,
    east_offset_m   DOUBLE PRECISION,
    dls_deg_30m     DOUBLE PRECISION,
    UNIQUE (wellbore_id, md_m)
);

-- 5. 3B Kuyu Yörüngeleri (M = Measured Depth, Z = -TVDSS)
CREATE TABLE core.trajectories (
    trajectory_id   SERIAL PRIMARY KEY,
    wellbore_id     INTEGER NOT NULL UNIQUE REFERENCES core.wellbores(wellbore_id) ON DELETE CASCADE,
    field_id        INTEGER NOT NULL REFERENCES core.fields(field_id),
    analysis_srid   INTEGER NOT NULL,
    geom_zm         GEOMETRY(LineStringZM) NOT NULL,
    geom_2d_4326    GEOMETRY(LineString, 4326) NOT NULL,
    min_md_m        DOUBLE PRECISION NOT NULL,
    max_md_m        DOUBLE PRECISION NOT NULL,
    max_dls_deg_30m DOUBLE PRECISION,
    station_count   INTEGER NOT NULL,
    calculated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Formasyon Tavan/Taban Derinlikleri
CREATE TABLE core.formation_tops (
    formation_top_id SERIAL PRIMARY KEY,
    wellbore_id      INTEGER NOT NULL REFERENCES core.wellbores(wellbore_id) ON DELETE CASCADE,
    formation_name   VARCHAR(120) NOT NULL,      -- Örn: 'Mardin Grubu', 'Garzan', 'Germav', 'Hugin'
    top_md_m         DOUBLE PRECISION NOT NULL,
    base_md_m        DOUBLE PRECISION,
    top_tvdss_m      DOUBLE PRECISION,
    base_tvdss_m     DOUBLE PRECISION,
    lithology        VARCHAR(80)                 -- Örn: 'Kireçtaşı', 'Şeyl', 'Kumtaşı'
);

-- 7. Sondaj NPT ve Risk Olayları (DDR'dan Çıkarılıp 3B Uzaya Yerleştirilmiş)
CREATE TABLE core.drilling_events (
    event_id            BIGSERIAL PRIMARY KEY,
    wellbore_id         INTEGER NOT NULL REFERENCES core.wellbores(wellbore_id) ON DELETE CASCADE,
    field_id            INTEGER NOT NULL REFERENCES core.fields(field_id),
    analysis_srid       INTEGER NOT NULL,
    report_date         DATE NOT NULL,
    md_start_m          DOUBLE PRECISION NOT NULL CHECK (md_start_m >= 0),
    md_end_m            DOUBLE PRECISION,
    tvdss_m             DOUBLE PRECISION,
    iadc_code           VARCHAR(16),             -- Örn: 'LC', 'SP', 'WC', 'GK'
    event_type          VARCHAR(64) NOT NULL,    -- 'LOST_CIRCULATION', 'STUCK_PIPE', 'WELLBORE_COLLAPSE', 'KICK'
    severity            VARCHAR(16) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    npt_hours           DOUBLE PRECISION NOT NULL DEFAULT 0 CHECK (npt_hours >= 0),
    mud_weight_sg       DOUBLE PRECISION,
    formation_name      VARCHAR(120),
    extraction_method   VARCHAR(32) NOT NULL,    -- 'IADC_CODE', 'RULE_TR', 'RULE_EN'
    extraction_conf     DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    raw_ddr_text        TEXT NOT NULL,
    language_code       CHAR(2) NOT NULL DEFAULT 'tr',
    geom_3d             GEOMETRY(PointZM) NOT NULL,
    geom_2d_4326        GEOMETRY(Point, 4326) NOT NULL,
    is_synthetic        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. Planlanan Kuyular
CREATE TABLE core.planned_wells (
    plan_id         SERIAL PRIMARY KEY,
    field_id        INTEGER NOT NULL REFERENCES core.fields(field_id),
    plan_name       VARCHAR(120) NOT NULL,
    analysis_srid   INTEGER NOT NULL,
    geom_zm         GEOMETRY(LineStringZM) NOT NULL,
    geom_2d_4326    GEOMETRY(LineString, 4326) NOT NULL,
    created_by      VARCHAR(64) NOT NULL DEFAULT CURRENT_USER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

#### `db/migrations/003_indexes_and_constraints.sql`

```sql
-- N-Boyutlu (3B/4B) GiST İndeksler: ST_3DDWithin ve &&& operatörü için kritik!
CREATE INDEX idx_trajectories_geom_zm_nd
    ON core.trajectories USING GIST (geom_zm gist_geometry_ops_nd);

CREATE INDEX idx_drilling_events_geom_3d_nd
    ON core.drilling_events USING GIST (geom_3d gist_geometry_ops_nd);

-- GeoServer 2B WMS/WFS/MVT yayınları için standart 2B GiST indeksler
CREATE INDEX idx_wells_surface_4326
    ON core.wells USING GIST (surface_geom_4326);

CREATE INDEX idx_trajectories_2d_4326
    ON core.trajectories USING GIST (geom_2d_4326);

CREATE INDEX idx_drilling_events_2d_4326
    ON core.drilling_events USING GIST (geom_2d_4326);

-- Analitik ve filtreleme indeksleri
CREATE INDEX idx_drilling_events_field_type
    ON core.drilling_events (field_id, event_type, severity);

CREATE INDEX idx_drilling_events_formation
    ON core.drilling_events (field_id, formation_name);

CREATE INDEX idx_formation_tops_wellbore_md
    ON core.formation_tops (wellbore_id, top_md_m);
```

### 7.3. Çekirdek 3B Risk Analizi SQL Fonksiyonu (`004_risk_analysis_functions.sql`)

Bu fonksiyon, yeni bir planlanan kuyunun yörüngesini belirli adımlarla (örn. her 25 m MD) örnekler; n-boyutlu 3B indeks üzerinden komşu olayları bulur, yanal ve düşey pencereyi ayrı ayrı uygular ve **derinlik dilimi + olay türü bazında NPT risk raporu** döndürür:

```sql
CREATE OR REPLACE FUNCTION core.analyze_planned_well_risk(
    p_plan_id             INTEGER,
    p_horizontal_radius_m DOUBLE PRECISION DEFAULT 1000.0,
    p_vertical_window_m   DOUBLE PRECISION DEFAULT 50.0,
    p_md_step_m           DOUBLE PRECISION DEFAULT 25.0,
    p_depth_bin_m         DOUBLE PRECISION DEFAULT 200.0
)
RETURNS TABLE (
    tvdss_bin_start_m     DOUBLE PRECISION,
    tvdss_bin_end_m       DOUBLE PRECISION,
    formation_name        VARCHAR,
    event_type            VARCHAR,
    offset_well_count     BIGINT,
    event_count           BIGINT,
    total_npt_hours       DOUBLE PRECISION,
    avg_npt_hours         DOUBLE PRECISION,
    min_horizontal_dist_m DOUBLE PRECISION,
    max_severity          VARCHAR,
    risk_score            DOUBLE PRECISION
)
LANGUAGE sql
STABLE
AS $$
WITH plan AS (
    SELECT pw.plan_id, pw.field_id, pw.analysis_srid, pw.geom_zm,
           ST_M(ST_StartPoint(pw.geom_zm)) AS start_md,
           ST_M(ST_EndPoint(pw.geom_zm))   AS end_md
    FROM core.planned_wells pw
    WHERE pw.plan_id = p_plan_id
),
sampled_points AS (
    SELECT
        p.field_id,
        md_val AS plan_md_m,
        (ST_Dump(ST_LocateAlong(p.geom_zm, md_val))).geom AS plan_pt_zm
    FROM plan p,
         LATERAL generate_series(
             p.start_md::numeric,
             p.end_md::numeric,
             p_md_step_m::numeric
         ) AS md_val
),
matched_events AS (
    -- Aynı olay birden fazla örnekleme noktasına düşebileceğinden
    -- olay başına en yakın plan noktasını seçiyoruz (DISTINCT ON).
    SELECT DISTINCT ON (e.event_id)
        e.event_id,
        e.wellbore_id,
        e.event_type,
        e.severity,
        e.npt_hours,
        COALESCE(e.formation_name, 'BİLİNMİYOR') AS formation_name,
        -ST_Z(sp.plan_pt_zm) AS plan_tvdss_m,
        ST_Distance(e.geom_3d, sp.plan_pt_zm) AS horizontal_dist_m,
        ABS(ST_Z(e.geom_3d) - ST_Z(sp.plan_pt_zm)) AS vertical_diff_m
    FROM sampled_points sp
    JOIN core.drilling_events e
      ON e.field_id = sp.field_id
     -- Aşama 1: 3B GiST indeksini (gist_geometry_ops_nd) tetikleyen kaba filtre
     AND ST_3DDWithin(e.geom_3d, sp.plan_pt_zm, GREATEST(p_horizontal_radius_m, p_vertical_window_m))
    WHERE
      -- Aşama 2: Anizotropik mühendislik penceresi (yanal != düşey)
      ST_Distance(e.geom_3d, sp.plan_pt_zm) <= p_horizontal_radius_m
      AND ABS(ST_Z(e.geom_3d) - ST_Z(sp.plan_pt_zm)) <= p_vertical_window_m
    ORDER BY e.event_id, ST_Distance(e.geom_3d, sp.plan_pt_zm) ASC
)
SELECT
    FLOOR(me.plan_tvdss_m / p_depth_bin_m) * p_depth_bin_m                        AS tvdss_bin_start_m,
    (FLOOR(me.plan_tvdss_m / p_depth_bin_m) + 1) * p_depth_bin_m                  AS tvdss_bin_end_m,
    me.formation_name::VARCHAR                                                     AS formation_name,
    me.event_type::VARCHAR                                                         AS event_type,
    COUNT(DISTINCT me.wellbore_id)                                                 AS offset_well_count,
    COUNT(*)                                                                       AS event_count,
    ROUND(SUM(me.npt_hours)::numeric, 2)::DOUBLE PRECISION                         AS total_npt_hours,
    ROUND(AVG(me.npt_hours)::numeric, 2)::DOUBLE PRECISION                         AS avg_npt_hours,
    ROUND(MIN(me.horizontal_dist_m)::numeric, 1)::DOUBLE PRECISION                 AS min_horizontal_dist_m,
    (ARRAY['LOW','MEDIUM','HIGH','CRITICAL'])[
        MAX(CASE me.severity
            WHEN 'LOW' THEN 1 WHEN 'MEDIUM' THEN 2 WHEN 'HIGH' THEN 3 ELSE 4
        END)
    ]::VARCHAR                                                                     AS max_severity,
    -- Basit, şeffaf ve açıklanabilir risk puanı (kara kutu ML değil!)
    ROUND((
        COUNT(*) * 15.0
        + COALESCE(SUM(me.npt_hours), 0) * 0.8
        + (1.0 - LEAST(MIN(me.horizontal_dist_m) / NULLIF(p_horizontal_radius_m, 0), 1.0)) * 25.0
    )::numeric, 1)::DOUBLE PRECISION                                               AS risk_score
FROM matched_events me
GROUP BY 1, 2, 3, 4
ORDER BY risk_score DESC, tvdss_bin_start_m ASC;
$$;
```

### 7.4. Satır Bazlı Güvenlik — Row-Level Security (`005_rls_security.sql`)

Bölge müdürlüklerinin yalnızca kendi sahalarındaki veriyi görmesi, merkez mühendisliğinin ise tüm sahaları görebilmesi için PostgreSQL RLS tanımlanır:

```sql
CREATE ROLE role_merkez_muhendis NOLOGIN;
CREATE ROLE role_batman_bolge   NOLOGIN;
CREATE ROLE role_adiyaman_bolge NOLOGIN;

ALTER TABLE core.drilling_events ENABLE ROW LEVEL SECURITY;

-- Merkez tüm satırları görebilir
CREATE POLICY rls_events_merkez ON core.drilling_events
    FOR SELECT TO role_merkez_muhendis
    USING (TRUE);

-- Bölge rolleri yalnızca kendi region_code'una ait sahaları görebilir
CREATE POLICY rls_events_batman ON core.drilling_events
    FOR SELECT TO role_batman_bolge
    USING (
        EXISTS (
            SELECT 1 FROM core.fields f
            WHERE f.field_id = drilling_events.field_id
              AND f.region_code IN ('BATMAN', 'SIRNAK')
        )
    );

CREATE POLICY rls_events_adiyaman ON core.drilling_events
    FOR SELECT TO role_adiyaman_bolge
    USING (
        EXISTS (
            SELECT 1 FROM core.fields f
            WHERE f.field_id = drilling_events.field_id
              AND f.region_code = 'ADIYAMAN'
        )
    );
```

### 7.5. Oracle ve MS SQL Server Federasyonu (`006_federation_fdw.sql`)

Enerji kurumlarında kuyu ana verisi sıklıkla Oracle'da (örn. Landmark/kurumsal ERP), kule günlük maliyet ve bakım kayıtları SQL Server'da tutulur. Veriyi kopyalamadan birleştirme (data virtualization) örneği:

```sql
-- 1) MS SQL Server bağlantısı (tds_fdw — özel Dockerfile'da derlenmiş)
CREATE EXTENSION IF NOT EXISTS tds_fdw;

CREATE SERVER mssql_rig_erp
    FOREIGN DATA WRAPPER tds_fdw
    OPTIONS (servername 'mssql', port '1433', database 'RigOpsERP', tds_version '7.4');

CREATE USER MAPPING FOR postgres
    SERVER mssql_rig_erp
    OPTIONS (username 'sa', password 'MssqlStrong!Pass2026');

CREATE FOREIGN TABLE federation.mssql_rig_daily_cost (
    rig_code        VARCHAR(32),
    well_uwi        VARCHAR(64),
    day_rate_usd    NUMERIC(12,2),
    rig_hp          INTEGER,
    rig_contractor  VARCHAR(64)
)
SERVER mssql_rig_erp
OPTIONS (schema_name 'dbo', table_name 'RigDailyCosts');

-- 2) Birleşik Finansal NPT Görünümü (PostGIS olayları + MSSQL günlük kule maliyeti)
CREATE OR REPLACE VIEW federation.v_npt_financial_impact AS
SELECT
    w.uwi,
    w.well_name,
    e.event_type,
    e.formation_name,
    e.npt_hours,
    r.rig_code,
    r.day_rate_usd,
    ROUND(((e.npt_hours / 24.0) * r.day_rate_usd)::numeric, 2) AS estimated_npt_cost_usd
FROM core.drilling_events e
JOIN core.wellbores wb ON wb.wellbore_id = e.wellbore_id
JOIN core.wells w      ON w.well_id = wb.well_id
LEFT JOIN federation.mssql_rig_daily_cost r ON r.well_uwi = w.uwi;
```

> **Oracle Entegrasyonu Notu (Pratik ve Sorunsuz Yaklaşım):** `oracle_fdw` derlemek için platforma özel Oracle Instant Client SDK gereklidir (özellikle Apple Silicon arm64 Mac'lerde kurulum kırılgandır). Bu nedenle dokümantasyonda iki yol sunulur:
>
> - **Önerilen (Taşınabilir):** Python `oracledb` (Thin Mode — C kütüphanesi gerektirmez, hem x86_64 hem arm64'te sorunsuz çalışır) ile Oracle Free 23ai'deki `WELL_MASTER` tablosundan artımlı senkronizasyon (`etl/src/adapters/oracle_master.py`).
> - **Linux x86_64 Sunucuda FDW İstenirse:** `oracle_fdw` kurulum talimatı `docker/postgis/Dockerfile` yorum satırlarında hazır verilir.

### 7.6. Yedekleme ve Point-in-Time Recovery (`pgBackRest`)

`docker/postgis/pgbackrest.conf`:

```ini
[global]
repo1-path=/var/lib/pgbackrest
repo1-retention-full=2
process-max=2
log-level-console=info
start-fast=y

[sondaj_cluster]
pg1-path=/var/lib/postgresql/data
pg1-user=postgres
```

`postgresql.conf` eklentisi:

```ini
archive_mode = on
archive_command = 'pgbackrest --stanza=sondaj_cluster archive-push %p'
wal_level = replica
max_wal_senders = 3
```

Temel operasyon komutları:

```bash
# Stanza oluşturma ve ilk tam yedek
docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster stanza-create
docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster --type=full backup
# Yedek durumunu doğrulama
docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster info
```

### 7.7. Faz 3 Zaman Serisi Bölümlendirme (`007_telemetry_partitions.sql`)

```sql
CREATE TABLE telemetry.rig_realtime_logs (
    log_id          BIGSERIAL,
    rig_code        VARCHAR(32) NOT NULL,
    wellbore_id     INTEGER NOT NULL,
    measured_at     TIMESTAMPTZ NOT NULL,
    bit_md_m        DOUBLE PRECISION NOT NULL,
    rop_m_hr        DOUBLE PRECISION,   -- Rate of Penetration
    wob_klbf        DOUBLE PRECISION,   -- Weight on Bit
    hookload_klbf   DOUBLE PRECISION,
    spp_bar         DOUBLE PRECISION,   -- Standpipe Pressure
    mud_flow_lpm    DOUBLE PRECISION,
    PRIMARY KEY (log_id, measured_at)
) PARTITION BY RANGE (measured_at);

CREATE TABLE telemetry.rig_realtime_logs_2026_12
    PARTITION OF telemetry.rig_realtime_logs
    FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');

-- Zaman serisi için düşük boyutlu BRIN indeksi
CREATE INDEX idx_realtime_measured_at_brin
    ON telemetry.rig_realtime_logs USING BRIN (measured_at);
```

---

## 8. Python ETL ve Türkçe/İngilizce DDR Ayrıştırma Hattı

### 8.1. Adaptör Tasarımı

Tüm veri kaynakları tek bir standart sözleşmeye dönüştürülür (`etl/src/adapters/base.py`):

- `VolveWitsmlAdapter`: Volve WITSML XML yörünge dosyalarını (`<trajectoryStation>`) ve İngilizce DDR kayıtlarını okur.
- `TpicTurkishDdrAdapter`: Türkçe günlük sondaj raporlarını (CSV/JSON/PDF metin) ve kara sahası sapma tablolarını okur.

> Mülakatta vurgu: *"Kurumun kendi DDR şablonu geldiğinde çekirdek veritabanı, PostGIS sorguları veya GeoServer değişmez; yalnızca `WellDataAdapter` sınıfından türeyen yeni bir adaptör yazılır."*

### 8.2. Minimum Eğrilik Referans Uygulaması (`etl/src/geo/minimum_curvature.py`)

```python
import math
from dataclasses import dataclass
from typing import List


@dataclass
class SurveyStation:
    md_m: float
    inc_deg: float
    azi_deg: float


@dataclass
class ComputedPoint:
    md_m: float
    north_m: float
    east_m: float
    tvd_m: float
    tvdss_m: float
    dls_deg_30m: float


def compute_minimum_curvature(
    stations: List[SurveyStation],
    rkb_elevation_m: float,
    grid_convergence_deg: float = 0.0,
) -> List[ComputedPoint]:
    """Minimum Curvature yöntemi ile 3B kuyu yörüngesi hesaplar."""
    if not stations:
        return []

    ordered = sorted(stations, key=lambda s: s.md_m)
    results: List[ComputedPoint] = []

    n_cum = 0.0
    e_cum = 0.0
    tvd_cum = 0.0

    first = ordered[0]
    results.append(
        ComputedPoint(
            md_m=first.md_m,
            north_m=0.0,
            east_m=0.0,
            tvd_m=first.md_m,
            tvdss_m=first.md_m - rkb_elevation_m,
            dls_deg_30m=0.0,
        )
    )
    tvd_cum = first.md_m

    for prev, curr in zip(ordered, ordered[1:]):
        dmd = curr.md_m - prev.md_m
        if dmd <= 0:
            raise ValueError(f"MD monoton artmalıdır: {prev.md_m} -> {curr.md_m}")

        i1 = math.radians(prev.inc_deg)
        i2 = math.radians(curr.inc_deg)
        a1 = math.radians((prev.azi_deg - grid_convergence_deg) % 360.0)
        a2 = math.radians((curr.azi_deg - grid_convergence_deg) % 360.0)

        cos_beta = math.cos(i2 - i1) - math.sin(i1) * math.sin(i2) * (1.0 - math.cos(a2 - a1))
        cos_beta = max(-1.0, min(1.0, cos_beta))
        beta = math.acos(cos_beta)

        rf = 1.0 if beta < 1e-7 else (2.0 / beta) * math.tan(beta / 2.0)

        dn = (dmd / 2.0) * (math.sin(i1) * math.cos(a1) + math.sin(i2) * math.cos(a2)) * rf
        de = (dmd / 2.0) * (math.sin(i1) * math.sin(a1) + math.sin(i2) * math.sin(a2)) * rf
        dtvd = (dmd / 2.0) * (math.cos(i1) + math.cos(i2)) * rf

        n_cum += dn
        e_cum += de
        tvd_cum += dtvd
        dls = (math.degrees(beta) / dmd) * 30.0

        results.append(
            ComputedPoint(
                md_m=curr.md_m,
                north_m=n_cum,
                east_m=e_cum,
                tvd_m=tvd_cum,
                tvdss_m=tvd_cum - rkb_elevation_m,
                dls_deg_30m=dls,
            )
        )

    return results
```

### 8.3. Katmanlı DDR Olay Çıkarımı (Kara Kutu Olmayan Yaklaşım)

Makine öğrenmesi iddialarını şişirmek yerine **şeffaf ve denetlenebilir** iki aşamalı çıkarım kullanılır:

1. **Aşama 1 — IADC Kodu Eşleme:** Raporda standart IADC/NPT kodu varsa doğrudan yüksek güvenle (`extraction_conf = 1.0`) eşlenir.
2. **Aşama 2 — Deterministik Türkçe / İngilizce Kural Motoru:** Sondaj jargonuna özel regex + yakınlık kuralları:

| Olay Türü (`event_type`) |  IADC  | Türkçe Anahtar Örüntüler (Sentetik TPIC Senaryosu)                                                         | İngilizce Örüntüler (Volve)                                                          |
| :--------------------------- | :----: | :-------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------- |
| `LOST_CIRCULATION`         | `LC` | `kayıp sirkülasyon`, `kaçak`, `çamur kaçağı`, `tam kaçak`, `kısmi kaçak`, `LCM basıldı` | `lost circulation`, `mud loss`, `total losses`, `partial loss`, `LCM pill`     |
| `STUCK_PIPE`               | `SP` | `boru sıkışması`, `dizi sıkıştı`, `takım sıkışması`, `jar vuruldu`, `kurtarma (fishing)` | `stuck pipe`, `pack off`, `differential sticking`, `jarring`, `fishing`        |
| `WELLBORE_COLLAPSE`        | `WC` | `kuyu göçmesi`, `duvar göçmesi`, `daralma`, `kavlama`, `tarama (reaming)`                         | `wellbore collapse`, `caving`, `tight hole`, `sloughing shale`, `back reaming` |
| `KICK`                     | `GK` | `gaz gelişi`, `kuyu akışı`, `BOP kapatıldı`, `kick`, `yüksek basınç zonu`                    | `gas kick`, `well kick`, `influx`, `shut in well`, `BOP closed`                |

### 8.4. Veri Kalite Kapıları (Data Quality Gates)

Veri `core` tablolarına yazılmadan önce otomatik kontrolden geçer; hatalı kayıtlar sessizce yutulmaz, `audit.etl_rejections` tablosuna gerekçesiyle yazılır:

- **Monoton MD Kontrolü:** $MD_{i} \le MD_{i-1}$ varsa reddet.
- **Fiziksel DLS Sınırı:** $\text{DLS} > 15^\circ / 30\text{ m}$ ise uyarı bayrağı düş.
- **Derinlik Aralığı Kontrolü:** Olayın MD değeri kuyunun `[min_md_m, max_md_m]` aralığı dışındaysa `ST_LocateAlong` çalıştırmadan reddet.
- **Geometri Geçerliliği:** PostGIS'te `ST_IsValid(geom_2d_4326)` ve `ST_NPoints(geom_zm) >= 2` doğrulaması.
- **CRS Tutarlılığı:** Kuyunun dönüşüm sonrası koordinatı sahanın beklenen coğrafi sınır kutusu (bounding box) dışındaysa (ör. X/Y yer değişmişse!) otomatik durdur.

---

## 9. GeoServer Kurulumu, Katmanlar ve SLD Stilleri

GeoServer elle tıklanarak değil, `docker/geoserver/bootstrap_geoserver.py` betiğiyle **REST API üzerinden tekrar üretilebilir** biçimde yapılandırılır.

### 9.1. Yayınlanacak Katmanlar (`workspace: sondaj`)

| Katman Adı                 | Kaynak                                         | Protokoller   | Açıklama                                                                                                        |
| :-------------------------- | :--------------------------------------------- | :------------ | :---------------------------------------------------------------------------------------------------------------- |
| `sondaj:wells`            | `core.wells` (`surface_geom_4326`)         | WMS, WFS      | Kuyu başları (gerçek / sentetik ayrımı ile)                                                                  |
| `sondaj:trajectories`     | `core.trajectories` (`geom_2d_4326`)       | WMS, WFS, MVT | Kuyu yörüngelerinin yüzey izdüşümü                                                                         |
| `sondaj:drilling_events`  | `core.drilling_events` (`geom_2d_4326`)    | WMS, WFS, MVT | NPT olayları; CQL filtresi (`event_type`, `formation_name`, `tvdss_m`)                                     |
| `sondaj:npt_heatmap`      | `core.drilling_events` + SLD `vec:Heatmap` | WMS           | NPT saat ağırlıklı mekânsal risk ısı haritası                                                             |
| `sondaj:plan_risk_events` | **Parametreli SQL View**                 | WMS, WFS      | `viewparams=plan_id:1;h_rad:1000;v_win:50` ile yalnızca seçili planın riskli komşu olaylarını döndürür |

### 9.2. Örnek SLD Stili (`docker/geoserver/styles/npt_events.sld`)

Olayları şiddetine göre renk ve boyuta ayıran SLD örneği:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0"
  xmlns="http://www.opengis.net/sld"
  xmlns:ogc="http://www.opengis.net/ogc">
  <NamedLayer>
    <Name>sondaj:drilling_events</Name>
    <UserStyle>
      <Title>Sondaj NPT Olay Şiddeti</Title>
      <FeatureTypeStyle>
        <Rule>
          <Name>CRITICAL</Name>
          <Title>Kritik Risk (Kick / Büyük Kayıp)</Title>
          <ogc:Filter>
            <ogc:PropertyIsEqualTo>
              <ogc:PropertyName>severity</ogc:PropertyName>
              <ogc:Literal>CRITICAL</ogc:Literal>
            </ogc:PropertyIsEqualTo>
          </ogc:Filter>
          <PointSymbolizer>
            <Graphic>
              <Mark>
                <WellKnownName>circle</WellKnownName>
                <Fill><CssParameter name="fill">#D92D20</CssParameter></Fill>
                <Stroke><CssParameter name="stroke">#FFFFFF</CssParameter></Stroke>
              </Mark>
              <Size>12</Size>
            </Graphic>
          </PointSymbolizer>
        </Rule>
        <Rule>
          <Name>HIGH</Name>
          <Title>Yüksek Risk</Title>
          <ogc:Filter>
            <ogc:PropertyIsEqualTo>
              <ogc:PropertyName>severity</ogc:PropertyName>
              <ogc:Literal>HIGH</ogc:Literal>
            </ogc:PropertyIsEqualTo>
          </ogc:Filter>
          <PointSymbolizer>
            <Graphic>
              <Mark>
                <WellKnownName>triangle</WellKnownName>
                <Fill><CssParameter name="fill">#F79009</CssParameter></Fill>
                <Stroke><CssParameter name="stroke">#FFFFFF</CssParameter></Stroke>
              </Mark>
              <Size>10</Size>
            </Graphic>
          </PointSymbolizer>
        </Rule>
        <Rule>
          <Name>MEDIUM_LOW</Name>
          <Title>Orta / Düşük Risk</Title>
          <ElseFilter/>
          <PointSymbolizer>
            <Graphic>
              <Mark>
                <WellKnownName>circle</WellKnownName>
                <Fill><CssParameter name="fill">#2E90FA</CssParameter></Fill>
              </Mark>
              <Size>7</Size>
            </Graphic>
          </PointSymbolizer>
        </Rule>
      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
```

---

## 10. .NET API ve İsteğe Bağlı Faz 3 (RabbitMQ + SignalR)

### 10.1. Faz 2 — .NET 8 Web API Uç Noktaları

Hafif, okunabilir ve doğrudan SQL/PostGIS gücünü yansıtan Minimal API / Controller yapısı (`Npgsql` + `Dapper`):

|  Metot  | Uç Nokta                                                   | Açıklama                                                                                   |
| :------: | :---------------------------------------------------------- | :------------------------------------------------------------------------------------------- |
| `GET` | `/api/health`                                             | PostGIS, GeoServer ve (aktifse) MSSQL/RabbitMQ sağlık kontrolü                            |
| `GET` | `/api/fields`                                             | Sahalar, analiz SRID'leri ve gerçek/sentetik bilgisi                                        |
| `GET` | `/api/wells/{wellId}/events`                              | Kuyuya ait 3B yerleştirilmiş NPT olayları                                                 |
| `POST` | `/api/plans`                                              | Yeni planlanan kuyu sapma listesini alır, Minimum Eğrilik ile `LINESTRING ZM` kaydeder   |
| `GET` | `/api/plans/{planId}/risk-report?hRadius=1000&vWindow=50` | `core.analyze_planned_well_risk` fonksiyonunu çalıştırıp JSON risk raporu döndürür |
| `GET` | `/api/plans/{planId}/risk-events.geojson`                 | Haritada göstermek üzere riskli komşu olayları GeoJSON olarak döndürür                |
| `GET` | `/api/federation/npt-cost`                                | *(Federation profili)* PostGIS + MSSQL birleşik tahmini NPT maliyet özeti                |

### 10.2. Faz 3 *(Opsiyonel)* — RabbitMQ Canlı Uyarı Akışı

Yalnızca Faz 1 ve Faz 2 tamamlandıktan sonra `--profile realtime` ile açılır:

```mermaid
sequenceDiagram
    participant Rep as "Volve Replayer (Python)"
    participant RMQ as "RabbitMQ (drilling.topic)"
    participant Wrk as ".NET Realtime Worker"
    participant PG as "PostGIS (core + telemetry)"
    participant UI as "Web Pano (SignalR)"

    Rep->>RMQ: Publish rig.TP1500.realtime (bit_md=2295m, rop, spp)
    RMQ->>Wrk: Deliver message
    Wrk->>PG: ST_LocateAlong(trajectory, 2295 + 50m lookahead)
    Wrk->>PG: ST_3DDWithin + TVD penceresi sorgusu
    PG-->>Wrk: 2 geçmiş kayıp sirkülasyon (2340m TVDSS, ort. 28 saat NPT)
    Wrk->>RMQ: Publish alerts.drilling (WARNING)
    Wrk->>UI: SignalR Broadcast("DrillingAlert", payload)
```

---

## 11. Doğrulama, Ölçüm ve Benchmark Planı

> **Revize Kuralı ("Sayıyla Konuş"):** Mülakatta *"yaptım"* demek yerine *"şu referansla karşılaştırdım, şu kadar hata/hızlanma ölçtüm"* demek projeyi 72'den 85+ seviyesine çıkarır.

### 11.1. Ölçülecek 4 Zorunlu Metrik

|      #      | Doğrulama Alanı                              | Yöntem                                                                                                                                                                                                     | Hedef Kabul Kriteri                                                    |
| :---------: | :--------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------- |
| **1** | **Minimum Eğrilik Doğruluğu**         | Python çıktısındaki $(E, N, TVD)$ değerlerini Volve WITSML'deki hazır koordinatlarla karşılaştır (`pytest etl/tests/test_minimum_curvature.py`)                                               | MAE < 0.25 m, Maksimum sapma < 1.0 m                                   |
| **2** | **3B GiST İndeks Hızlanması**         | `scripts/run_benchmarks.py` ile 500.000 sentetik 3B olay üret; `gist_geometry_ops_nd` **yokken** (Seq Scan) ve **varken** (Index Scan) `EXPLAIN (ANALYZE, BUFFERS)` sürelerini kıyasla | En az 20x hızlanma; indeksli sorgu < 50 ms                            |
| **3** | **ED50 → TUREF / ETRS89 Dönüşümü** | Bilinen kontrol noktalarında (Volve `23031 → 25831` ve Türkiye `23037/23038 → 5257/5258`) varsayılan EPSG dönüşümü ile açık 7-parametre/ızgara dönüşümü farkını ölç               | Fark belgelenmiş ve `crs_accuracy_m` kaydedilmiş                   |
| **4** | **DDR Olay Çıkarım Kalitesi**         | Elle etiketlenmiş 100 örnek rapor satırı (50 Volve EN + 50 Sentetik TR) üzerinde Precision, Recall, F1 hesapla                                                                                         | F1 ≥ 0.85; yanlış pozitif/negatif örnekler raporda analiz edilmiş |

### 11.2. Benchmark SQL Örneği (`EXPLAIN ANALYZE`)

```sql
-- İndekssiz ölçüm (yalnızca test oturumunda):
SET enable_indexscan = off;
SET enable_bitmapscan = off;
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM core.analyze_planned_well_risk(1, 1000, 50, 25, 200);

-- 3B GiST indeksli ölçüm:
RESET enable_indexscan;
RESET enable_bitmapscan;
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM core.analyze_planned_well_risk(1, 1000, 50, 25, 200);
```

### 11.3. README İçin Sonuç Tablosu Şablonu

Proje tamamlandığında ölçülen gerçek rakamlar bu tabloya doldurulur:

| Metrik                                                  | Ölçülen Değer | Not / Ortam                           |
| :------------------------------------------------------ | :---------------: | :------------------------------------ |
| Minimum Curvature MAE (Volve)                           |     `___ m`     | N kuyu, M istasyon                    |
| 3B Risk Sorgusu (İndekssiz — 500k olay)               |    `___ ms`    | `Seq Scan`, shared buffers hit/read |
| 3B Risk Sorgusu (`gist_geometry_ops_nd` — 500k olay) |    `___ ms`    | `___x` hızlanma                    |
| ED50 → TUREF Dönüşüm Farkı                        |     `___ m`     | Kullanılan PROJ pipeline sürümü   |
| Türkçe DDR Olay Çıkarımı (F1)                     |      `___`      | 50 etiketli sentetik satır           |

---

## 12. Uçtan Uca Docker & Docker Compose Altyapısı

Tüm servisler tek bir `docker-compose.yml` içinde **Docker Compose Profilleri (`profiles`)** ile yönetilir. Böylece standart bir dizüstü bilgisayarda bile bellek şişmeden yalnızca aktif faz çalıştırılabilir:

- **Varsayılan (`docker compose up -d`):** `postgis`, `geoserver`, `api`, `web` (Faz 1 + Faz 2 — ~2–3 GB RAM)
- **Federasyon (`--profile federation`):** `mssql` + `oracle` eklenir (+3–4 GB RAM)
- **Canlı Uyarı (`--profile realtime`):** `rabbitmq` + `realtime-worker` eklenir (+1 GB RAM)
- **ETL (`--profile etl`):** Tek seferlik çalışan Python veri yükleyici konteyner

### 12.1. `.env.example`

```env
# PostgreSQL + PostGIS
POSTGRES_DB=sondaj_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=SondajPostgis!2026
POSTGRES_PORT=5432

# GeoServer
GEOSERVER_ADMIN_USER=admin
GEOSERVER_ADMIN_PASSWORD=SondajGeo!2026
GEOSERVER_PORT=8080

# .NET API & Web
API_PORT=5050
WEB_PORT=3000

# Federasyon Profili (Opsiyonel)
MSSQL_SA_PASSWORD=MssqlStrong!Pass2026
MSSQL_PORT=1433
ORACLE_PASSWORD=OracleStrong!2026
ORACLE_APP_USER=sondaj_ora
ORACLE_APP_PASSWORD=SondajOra!2026
ORACLE_PORT=1521

# Faz 3 Canlı Uyarı Profili (Opsiyonel)
RABBITMQ_USER=sondaj_mq
RABBITMQ_PASS=RabbitMq!2026
RABBITMQ_PORT=5672
RABBITMQ_MGMT_PORT=15672
```

### 12.2. Özel PostGIS Dockerfile (`docker/postgis/Dockerfile`)

Standart `postgis/postgis` imajında `tds_fdw` ve `pgbackrest` hazır gelmez. Bu Dockerfile ile tek adımda eklenir:

```dockerfile
FROM postgis/postgis:16-3.4

ENV DEBIAN_FRONTEND=noninteractive

# pgBackRest, FreeTDS (SQL Server FDW) ve derleme araçları
RUN apt-get update && apt-get install -y --no-install-recommends \
    pgbackrest \
    freetds-dev \
    libsybdb5 \
    postgresql-server-dev-16 \
    git \
    make \
    gcc \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# tds_fdw kaynağından derleme
RUN git clone --depth 1 https://github.com/tds-fdw/tds_fdw.git /tmp/tds_fdw \
    && cd /tmp/tds_fdw \
    && make USE_PGXS=1 \
    && make USE_PGXS=1 install \
    && rm -rf /tmp/tds_fdw

# Derleme bağımlılıklarını temizle (imaj boyutunu küçült)
RUN apt-get purge -y --auto-remove \
    git \
    make \
    gcc \
    postgresql-server-dev-16 \
    && apt-get clean

# pgBackRest yedekleme dizini
RUN mkdir -p /var/lib/pgbackrest /var/log/pgbackrest /etc/pgbackrest \
    && chown -R postgres:postgres /var/lib/pgbackrest /var/log/pgbackrest /etc/pgbackrest

COPY pgbackrest.conf /etc/pgbackrest/pgbackrest.conf
```

### 12.3. Python ETL Dockerfile (`docker/etl/Dockerfile`)

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# pyproj / lxml için sistem bağımlılıkları
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    libxml2-dev \
    libxslt1-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY etl/pyproject.toml /app/
RUN pip install --no-cache-dir \
    psycopg[binary]>=3.2 \
    pyproj>=3.6 \
    shapely>=2.0 \
    lxml>=5.2 \
    pydantic>=2.7 \
    requests>=2.32 \
    oracledb>=2.3 \
    pika>=1.3 \
    pytest>=8.2

COPY etl/ /app/etl/
COPY scripts/ /app/scripts/
COPY docker/geoserver/ /app/geoserver_bootstrap/

ENTRYPOINT ["python"]
```

### 12.4. .NET 8 API Dockerfile (`docker/api/Dockerfile`)

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /src

COPY src/SondajHafizasi.Api/SondajHafizasi.Api.csproj src/SondajHafizasi.Api/
RUN dotnet restore src/SondajHafizasi.Api/SondajHafizasi.Api.csproj

COPY src/SondajHafizasi.Api/ src/SondajHafizasi.Api/
RUN dotnet publish src/SondajHafizasi.Api/SondajHafizasi.Api.csproj -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS runtime
WORKDIR /app
COPY --from=build /app/publish .

ENV ASPNETCORE_URLS=http://+:8080
EXPOSE 8080
ENTRYPOINT ["dotnet", "SondajHafizasi.Api.dll"]
```

### 12.5. Ana `docker-compose.yml`

```yaml
name: sondaj-hafizasi

networks:
  sondaj-net:
    driver: bridge

volumes:
  postgis_data:
  pgbackrest_repo:
  geoserver_data:
  mssql_data:
  oracle_data:
  rabbitmq_data:

services:
  # ============================================================
  # FAZ 1 & 2 — ÇEKİRDEK SERVİSLER (Varsayılan olarak ayağa kalkar)
  # ============================================================
  postgis:
    build:
      context: ./docker/postgis
      dockerfile: Dockerfile
    container_name: sondaj-postgis
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_INITDB_ARGS: "--data-checksums --encoding=UTF8"
    ports:
      - "${POSTGRES_PORT:-5432}:5432"
    volumes:
      - postgis_data:/var/lib/postgresql/data
      - pgbackrest_repo:/var/lib/pgbackrest
      - ./db/migrations:/docker-entrypoint-initdb.d:ro
    networks:
      - sondaj-net
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 10s
      timeout: 5s
      retries: 10

  geoserver:
    image: kartoza/geoserver:2.28.4
    container_name: sondaj-geoserver
    restart: unless-stopped
    environment:
      GEOSERVER_ADMIN_USER: ${GEOSERVER_ADMIN_USER}
      GEOSERVER_ADMIN_PASSWORD: ${GEOSERVER_ADMIN_PASSWORD}
      INITIAL_MEMORY: 1G
      MAXIMUM_MEMORY: 2G
      STABLE_EXTENSIONS: vectortiles-plugin,wps-plugin
      SAMPLE_DATA: "false"
    ports:
      - "${GEOSERVER_PORT:-8080}:8080"
    volumes:
      - geoserver_data:/opt/geoserver/data_dir
    depends_on:
      postgis:
        condition: service_healthy
    networks:
      - sondaj-net
    healthcheck:
      test: ["CMD-SHELL", "curl -sf http://localhost:8080/geoserver/web/ > /dev/null"]
      interval: 15s
      timeout: 10s
      retries: 12
      start_period: 45s

  api:
    build:
      context: .
      dockerfile: docker/api/Dockerfile
    container_name: sondaj-api
    restart: unless-stopped
    environment:
      ASPNETCORE_ENVIRONMENT: Development
      ConnectionStrings__PostGIS: "Host=postgis;Port=5432;Database=${POSTGRES_DB};Username=${POSTGRES_USER};Password=${POSTGRES_PASSWORD}"
      GeoServer__PublicUrl: "http://localhost:${GEOSERVER_PORT:-8080}/geoserver"
    ports:
      - "${API_PORT:-5050}:8080"
    depends_on:
      postgis:
        condition: service_healthy
    networks:
      - sondaj-net

  web:
    image: nginx:1.27-alpine
    container_name: sondaj-web
    restart: unless-stopped
    ports:
      - "${WEB_PORT:-3000}:80"
    volumes:
      - ./src/web:/usr/share/nginx/html:ro
    depends_on:
      - api
      - geoserver
    networks:
      - sondaj-net

  # ============================================================
  # ETL / VERİ YÜKLEME & BENCHMARK (İsteğe bağlı çalıştırılır)
  # ============================================================
  etl:
    build:
      context: .
      dockerfile: docker/etl/Dockerfile
    container_name: sondaj-etl
    profiles: ["etl"]
    environment:
      PG_DSN: "postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgis:5432/${POSTGRES_DB}"
      GEOSERVER_URL: "http://geoserver:8080/geoserver/rest"
      GEOSERVER_USER: ${GEOSERVER_ADMIN_USER}
      GEOSERVER_PASSWORD: ${GEOSERVER_ADMIN_PASSWORD}
      ORACLE_DSN: "oracle:1521/FREEPDB1"
      ORACLE_USER: ${ORACLE_APP_USER}
      ORACLE_PASSWORD: ${ORACLE_APP_PASSWORD}
    volumes:
      - ./data:/app/data
      - ./docs/benchmarks:/app/benchmarks
    depends_on:
      postgis:
        condition: service_healthy
    networks:
      - sondaj-net

  # ============================================================
  # FEDERASYON PROFİLİ — ORACLE & SQL SERVER (--profile federation)
  # ============================================================
  mssql:
    image: mcr.microsoft.com/mssql/server:2022-latest
    # Apple Silicon (arm64) Mac'lerde x86_64 emülasyonu için:
    platform: linux/amd64
    container_name: sondaj-mssql
    profiles: ["federation"]
    restart: unless-stopped
    environment:
      ACCEPT_EULA: "Y"
      MSSQL_PID: Express
      MSSQL_SA_PASSWORD: ${MSSQL_SA_PASSWORD}
    ports:
      - "${MSSQL_PORT:-1433}:1433"
    volumes:
      - mssql_data:/var/opt/mssql
      - ./db/seed/mssql_init.sql:/seed/mssql_init.sql:ro
    networks:
      - sondaj-net
    healthcheck:
      test: ["CMD", "/opt/mssql-tools18/bin/sqlcmd", "-S", "localhost", "-U", "sa", "-P", "${MSSQL_SA_PASSWORD}", "-Q", "SELECT 1", "-C"]
      interval: 15s
      timeout: 5s
      retries: 10

  oracle:
    image: gvenzl/oracle-free:23-slim-faststart
    container_name: sondaj-oracle
    profiles: ["federation"]
    restart: unless-stopped
    environment:
      ORACLE_PASSWORD: ${ORACLE_PASSWORD}
      APP_USER: ${ORACLE_APP_USER}
      APP_USER_PASSWORD: ${ORACLE_APP_PASSWORD}
    ports:
      - "${ORACLE_PORT:-1521}:1521"
    volumes:
      - oracle_data:/opt/oracle/oradata
      - ./db/seed/oracle_init.sql:/container-entrypoint-initdb.d/01_init.sql:ro
    networks:
      - sondaj-net
    healthcheck:
      test: ["CMD", "healthcheck.sh"]
      interval: 15s
      timeout: 10s
      retries: 15

  # ============================================================
  # FAZ 3 (OPSİYONEL) — CANLI UYARI PROFİLİ (--profile realtime)
  # ============================================================
  rabbitmq:
    image: rabbitmq:3.13-management-alpine
    container_name: sondaj-rabbitmq
    profiles: ["realtime"]
    restart: unless-stopped
    environment:
      RABBITMQ_DEFAULT_USER: ${RABBITMQ_USER}
      RABBITMQ_DEFAULT_PASS: ${RABBITMQ_PASS}
    ports:
      - "${RABBITMQ_PORT:-5672}:5672"
      - "${RABBITMQ_MGMT_PORT:-15672}:15672"
    volumes:
      - rabbitmq_data:/var/lib/rabbitmq
    networks:
      - sondaj-net
    healthcheck:
      test: ["CMD", "rabbitmq-diagnostics", "-q", "ping"]
      interval: 10s
      timeout: 5s
      retries: 8
```

### 12.6. macOS (Apple Silicon arm64) ve Donanım Uyumluluk Notları

1. **Docker Desktop Bellek Ayarı:** Yalnızca Faz 1+2 için **4 GB RAM** yeterlidir. `--profile federation` (Oracle + MSSQL birlikte) açılacaksa Docker Desktop bellek limitini en az **8 GB RAM** yapın.
2. **Apple Silicon (M1/M2/M3/M4):**
   - `postgis/postgis:16-3.4`, `kartoza/geoserver`, `rabbitmq` ve `gvenzl/oracle-free:23-slim-faststart` güncel çoklu mimari (arm64) veya Rosetta desteğiyle çalışır.
   - `mcr.microsoft.com/mssql/server:2022-latest` x86_64 imajıdır; Docker Desktop ayarlarında *"Use Rosetta for x86_64/amd64 emulation on Apple Silicon"* seçeneği açık olmalıdır.
3. **Veritabanı Migration Sırası:** `/docker-entrypoint-initdb.d` yalnızca veri hacmi (`postgis_data`) ilk kez boş oluşturulduğunda çalışır. Şemayı sıfırdan kurmak için `docker compose down -v` kullanılır.

---

## 13. Kurulum, Çalıştırma ve Doğrulama Komutları

### 13.1. `Makefile`

```makefile
.PHONY: up up-all down logs etl geoserver-init test benchmark backup

up:
	cp -n .env.example .env || true
	docker compose up -d --build

up-federation:
	docker compose --profile federation up -d --build

up-all:
	docker compose --profile federation --profile realtime up -d --build

down:
	docker compose --profile federation --profile realtime down

reset:
	docker compose --profile federation --profile realtime down -v

etl:
	docker compose --profile etl run --rm etl scripts/generate_turkey_synthetic.py
	docker compose --profile etl run --rm etl -m etl.src.loader

geoserver-init:
	docker compose --profile etl run --rm etl geoserver_bootstrap/bootstrap_geoserver.py

test:
	docker compose --profile etl run --rm etl -m pytest etl/tests -v

benchmark:
	docker compose --profile etl run --rm etl scripts/run_benchmarks.py

backup:
	docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster stanza-create || true
	docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster --type=full backup
	docker exec -u postgres sondaj-postgis pgbackrest --stanza=sondaj_cluster info
```

### 13.2. Adım Adım İlk Ayağa Kaldırma Akışı

```bash
# 1. Ortam dosyasını oluştur ve temel servisleri (Faz 1 + Faz 2) başlat
cp .env.example .env
make up

# 2. Servislerin sağlıklı (healthy) olduğunu doğrula
docker compose ps

# 3. Sentetik Türkiye + örnek Volve verisini yükle
make etl

# 4. GeoServer katmanlarını ve SLD stillerini REST API ile otomatik yayınla
make geoserver-init

# 5. Birim testleri, Minimum Curvature doğrulaması ve 3B indeks benchmarkını çalıştır
make test
make benchmark

# 6. pgBackRest tam yedeğini test et
make backup
```

### 13.3. Servis Erişim Adresleri

- **Web Harita & Risk Panosu:** `http://localhost:3000`
- **.NET Swagger / OpenAPI:** `http://localhost:5050/swagger`
- **GeoServer Yönetim & WMS/WFS:** `http://localhost:8080/geoserver`
- **RabbitMQ Yönetim (Faz 3 aktifse):** `http://localhost:15672`

---

## 14. 5 Dakikalık Mülakat Demo Senaryosu ve Zor Sorular

### 14.1. Dakika Dakika Canlı Demo Akışı

|         Dakika         | Ekranda Gösterilen                                                                                      | Vurgulanacak Mesaj                                                                                                                                      |
| :--------------------: | :------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **0:00 – 1:00** | Haritada Volve ve (sentetik) Güneydoğu sahaları + GeoServer ısı haritası                           | *"Veriler tamamen kurum içinde; ham SRID saklanıyor, her saha kendi TUREF/UTM metrik diliminde analiz ediliyor."*                                   |
| **1:00 – 2:15** | Yeni bir kuyu planı yüklenir → `.NET API` üzerinden 3B risk raporu ve harita vurgusu gelir         | *"Yanal 1.000 m ve düşey ±50 m TVDSS penceresinde geçmiş NPT olayları formasyon bazında gruplanıyor; rakım farkı TVDSS ile düzeltiliyor."* |
| **2:15 – 3:15** | `psql` ekranında `EXPLAIN (ANALYZE, BUFFERS)` + RLS rol geçişi (`SET ROLE role_batman_bolge`)   | *"500 bin olayda `gist_geometry_ops_nd` indeksiyle sorgu X ms'ye düşüyor; bölge rolü yalnızca kendi sahasını görüyor."*                   |
| **3:15 – 4:15** | Doğrulama sonuçları (Minimum Curvature hata payı + Türkçe DDR F1 + MSSQL FDW maliyet görünümü) | *"Sadece kod yazmadım, sapma hesabını Volve referansına karşı ölçtüm; eski SQL Server/Oracle sistemlerini sökmeden entegre ettim."*         |
| **4:15 – 5:00** | *(Faz 3 yapıldıysa)* Canlı kuyu akışı replay → matkap riskli zona 50 m kala uyarı              | *"Aynı 3B model yalnızca planlamada değil, operasyon anında erken uyarıda da çalışıyor."*                                                    |

### 14.2. Mülakatta Gelebilecek 6 Zor Soru ve Hazır Cevaplar

1. **"Bunu SLB / Halliburton yazılımları zaten yapıyor, senin farkın ne?"**

   > *"Ticari paketlerin bunu yaptığını biliyorum. Benim iddiam ilk kez yapmak değil; açık kaynaklı, kurum verisi dışarı çıkmadan on-premise çalışabilen, doğrudan PostGIS 3B çekirdeğine oturan ve kurumun mevcut Oracle/SQL Server altyapısına ve Türkçe DDR formatına uyarlanabilen bir veri altyapısı kurmak."*
   >
2. **"Volve deniz (offshore) sahası, biz kara (onshore) sondajı yapıyoruz; ne fark eder?"**

   > *"Haklısınız, en önemli farklardan biri kara sahalarındaki yüksek ve değişken kuyu başı rakımları (RKB) ile 3° TUREF dilimleri. Bu yüzden düşey eksende TVD değil `Z = -TVDSS` kullandım; farklı rakımlı iki kara kulesi aynı formasyonda doğru eşleşiyor. Ayrıca Türkiye kara sahası ve Türkçe DDR için ayrı adaptör ve sentetik test seti kurdum."*
   >
3. **"Neden tüm Türkiye için tek bir TUREF projeksiyonu seçmedin?"**

   > *"Türkiye 26°–45° D arasında 7 adet 3° TM dilimine (`EPSG:5253`–`5259`) yayılıyor. Tek dilimde kenarlara doğru ölçek bozulması artar. Bu yüzden her sahaya kendi yerel analiz SRID'ini (ör. Adıyaman TM39 `5257`, Batman/Gabar TM42 `5258`) tanımladım; global harita gösterimi için ayrı 2B sütun tuttum."*
   >
4. **"Gerçek zamanlı uyarıda RabbitMQ yerine PostgreSQL `LISTEN/NOTIFY` yetmez miydi?"**

   > *"Tek kule ve küçük hacimde `LISTEN/NOTIFY` yeterdi; zaten canlı uyarıyı bu yüzden opsiyonel Faz 3 olarak ayırdım. Çok sayıda kuleden gelen yüksek frekanslı sensör akışında mesaj kaybını önlemek, tüketiciyi yalıtmak ve yeniden işleme (dead-letter) yönetmek için RabbitMQ topic mimarisi gerekir."*
   >
5. **"Türkçe raporlar çok düzensiz yazılıyor, regex/kural motoru yeterli mi?"**

   > *"Saha raporlarının serbest metin olduğunu biliyorum. Bu yüzden katmanlı kurdum: önce varsa standart IADC kodu, yoksa sondaj sözlüğüyle kural tabanlı çıkarım. Kurum içi gerçek arşivle çalışıldığında bu katman aynı arayüzle yerel çalışan (on-prem) bir dil modeli sınıflandırıcısıyla genişletilebilir; üstelik her olayda `extraction_conf` ve ham metin saklandığı için mühendis sonucu denetleyebilir."*
   >
6. **"Bu proje resmî kurum verisi içeriyor mu?"**

   > *"Hayır. Yalnızca Equinor'un kamuya açık Volve veri seti ve açıkça `is_synthetic = true` olarak işaretlenmiş sentetik Türkiye test verileri kullanılmıştır."*
   >

---

> **Sorumluluk ve Veri Bildirimi:** Bu dokümantasyon eğitim, mimari tasarım ve portföy geliştirme amaçlıdır. Herhangi bir kurumun (TPIC, TPAO, Tüpraş vb.) gizli, ticari veya resmî saha verisini içermez.
