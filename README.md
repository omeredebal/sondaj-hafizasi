# Sondaj Hafızası — 3B CBS Tabanlı Sondaj Risk & Kurumsal Hafıza Sistemi

[![CI](https://github.com/omeredebal/sondaj-hafizasi/actions/workflows/ci.yml/badge.svg)](https://github.com/omeredebal/sondaj-hafizasi/actions/workflows/ci.yml)

**Sondaj Hafızası**, petrol ve doğal gaz kara sondajı operasyonlarında tekrar eden **NPT (Planlanmamış Duruş Süresi)** olaylarını (kayıp sirkülasyon, boru sıkışması, kuyu duvarı göçmesi, gaz gelişi/kick) günlük sondaj raporlarından (DDR) çıkarıp **PostGIS 3B (`LINESTRING ZM` / `POINT ZM`)** uzayına yerleştiren, kurum içi (*on-premise*) çalışabilen açık kaynaklı bir karar destek ve CBS veri altyapısıdır.

- **Detaylı Mimari & Docker Dokümantasyonu:** [docs/SONDAJ_HAFIZASI_PROJE_DOKUMANTASYONU.md](docs/SONDAJ_HAFIZASI_PROJE_DOKUMANTASYONU.md)
- **5 Günlük Çalışma & Mülakat Hazırlık Rehberi:** [docs/CALISMA_VE_MULAKAT_REHBERI.md](docs/CALISMA_VE_MULAKAT_REHBERI.md)

---

## Öne Çıkan Mühendislik Kararları

- **PostGIS 4B/3B Çekirdek (`LINESTRING ZM`):** `X = Easting`, `Y = Northing`, `Z = -TVDSS` (farklı rakımlı kara kulelerini aynı yeraltı formasyon kotunda hizalar), `M = MD` (ölçülen derinlik). DDR satırındaki derinlikler `ST_LocateAlong` ile gerçek 3B noktaya dönüştürülür.
- **Anizotropik 3B Offset Analizi:** N-boyutlu `gist_geometry_ops_nd` indeksiyle `ST_3DDWithin` üzerinden kaba eleme yapılıp, yanal mesafe (örn. `1.500 m`) ile düşey TVDSS penceresi (örn. `±75 m`) ayrı filtrelenir.
- **Türkiye Çoklu TUREF Dilimleri & Ham SRID Koruması:** Tek projeksiyon kullanmak yerine her saha kendi 3° TUREF diliminde analiz edilir (`EPSG:5257` TM39 Adıyaman, `EPSG:5258` TM42 Batman/Gabar, `EPSG:25831` Volve); kaynak ED50 koordinatları asla kaybedilmez.
- **Kurumsal RDBMS & DBA Pratikleri:** Bölge müdürlüğü bazlı Satır Bazlı Güvenlik (**RLS**), **pgBackRest** yedekleme/kurtarma, **MS SQL Server (`tds_fdw`)** ve **Oracle Free 23ai (`oracledb`)** veri federasyonu, GeoServer **REST API + SLD** otomatik yayını ve opsiyonel Faz 3 **RabbitMQ + .NET SignalR** canlı uyarı akışı.

---

## Hızlı Başlangıç (Docker Compose)

```bash
# 1. Çekirdek Faz 1 & 2 servislerini başlat (PostGIS, GeoServer, .NET 8 API, Web)
make up

# 2. Sentetik Türkiye kara sahası + örnek Equinor Volve verisini üret ve PostGIS'e yükle
make etl

# 3. GeoServer katmanlarını, parametreli SQL View'u ve SLD stillerini REST ile yayınla
make geoserver-init

# 4. Birim, Minimum Eğrilik ve DDR doğrulama testlerini çalıştır
make test

# 5. 500.000 olayla 3B GiST indeks EXPLAIN ANALYZE benchmarkını çalıştır
make benchmark
```

### İsteğe Bağlı Profiller
- **Oracle + MS SQL Server Federasyonu:** `make up-federation && make federation-init`
- **Faz 3 Canlı Kule Uyarı Akışı (RabbitMQ + SignalR):** `make up-realtime && make replay`
- **pgBackRest Tam Yedek:** `make backup`

### Servis Adresleri
| Servis | Adres |
| :--- | :--- |
| Web Harita & Risk Panosu | `http://localhost:3000` |
| .NET 8 Swagger / OpenAPI | `http://localhost:5050/swagger` |
| GeoServer Yönetim & WMS/WFS | `http://localhost:8080/geoserver` |
| RabbitMQ Yönetim *(Faz 3)* | `http://localhost:15672` |

---

## Doğrulama Sonuçları

| Test / Metrik | Sonuç | Yöntem |
| :--- | :---: | :--- |
| Minimum Curvature Analitik Çeyrek Çember | **< 0.0001 m** | Bağımsız $R = 2L/\pi$ teorik doğrulama |
| WITSML 1.4.1 Referans Kuyu (15/9-F-12) | **MAE < 0.01 m** | 9 istasyon, XML parser + 3B kıyaslama |
| Türkçe + İngilizce DDR Çıkarıcı | **Precision/Recall/F1 = 1.00** | 16 etiketli pozitif/negatif test satırı |
| 3B GiST İndeks (`gist_geometry_ops_nd`, 500k olay) | `make benchmark` ile üretilir | `docs/benchmarks/postgis_3d_benchmark.md` |

---

## Veri ve Sorumluluk Bildirimi

- **Equinor Volve** örnekleri açık veri standardı WITSML 1.4.1 formatındadır (`is_synthetic = false`).
- **Türkiye kara sahaları** (Gabar, Batman, Adıyaman) ve Türkçe DDR metinleri eğitim/portföy amaçlı üretilmiş **%100 sentetik** verilerdir (`is_synthetic = true`). Hiçbir resmî TPIC/TPAO kuyu koordinatı veya gizli operasyonel veri içermez.
