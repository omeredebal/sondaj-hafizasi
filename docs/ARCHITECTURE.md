# Sondaj Hafızası — Sistem Mimarisi ve Teknik Tasarım

Bu belge, **Sondaj Hafızası** 3B CBS tabanlı sondaj risk ve kurumsal hafıza sisteminin veri modeli, jeodezik projeksiyon stratejisi, veritabanı yönetimi, ETL hattı ve servis mimarisini teknik ayrıntılarıyla açıklar.

---

## 1. Veri Modeli ve 3B Konvansiyonlar

### 1.1. `LINESTRING ZM` ve Düşey Referans (`Z = -TVDSS`, `M = MD`)
Kara sondajı sahalarında (ör. dağlık arazide +640 m ile +1.520 m arasında değişen kule rakımları) farklı tepelerdeki iki kuyunun aynı yeraltı formasyonunu karşılaştırabilmesi için düşey eksende **TVD** yerine ortalama deniz seviyesine göre derinlik (**TVDSS**) kullanılır:

$$\text{TVDSS} = \text{TVD} - \text{RKB}, \qquad Z = -\text{TVDSS} = \text{RKB} - \text{TVD}$$

Her kuyu yörüngesi PostGIS'te 4 boyutlu `GEOMETRY(LineStringZM)` olarak depolanır:
- **X:** Yerel metrik analiz sisteminde Easting (m)
- **Y:** Yerel metrik analiz sisteminde Northing (m)
- **Z:** Deniz seviyesine göre kot (`-TVDSS`, m)
- **M:** Ölçülen derinlik (`MD`, m)

Günlük sondaj raporlarından (DDR) çıkarılan bir olayın ölçülen derinliği (`md_start_m`), PostGIS lineer referanslama fonksiyonu ile gerçek 3B uzay noktasına (`PointZM`) dönüştürülür:

```sql
SELECT (ST_Dump(ST_LocateAlong(t.geom_zm, p_md_m))).geom AS geom_3d
FROM core.trajectories t
WHERE t.wellbore_id = p_wellbore_id;
```

### 1.2. Anizotropik 3B Offset Arama
Sondaj risk analizinde yanal arama yarıçapı (örn. `1.500 m`) ile düşey stratigrafik pencere (örn. `±75 m`) aynı ölçekte değildir. `core.analyze_planned_well_risk` fonksiyonu iki aşamalı filtre uygular:
1. **N-Boyutlu İndeks Kaba Elemesi:** `ST_3DDWithin(e.geom_3d, sp.plan_pt_zm, GREATEST(h_radius, v_window))` ifadesi `gist_geometry_ops_nd` 3B GiST indeksini kullanır.
2. **Anizotropik Mühendislik Filtresi:** `ST_Distance(e.geom_3d, sp.plan_pt_zm) <= h_radius` ve `ABS(ST_Z(e.geom_3d) - ST_Z(sp.plan_pt_zm)) <= v_window`.

---

## 2. Jeodezik Koordinat Sistemi (CRS) Stratejisi

Türkiye **26° D – 45° D** boylamları arasında 7 adet 3° TUREF Transverse Mercator dilimine (`EPSG:5253`–`5259`) yayılır. Ülke geneli tek bir dilime zorlandığında kenarlarda ölçek deformasyonu büyür. Bu nedenle sistem havza bazlı çoklu SRID mimarisi uygular:

| Saha | Kaynak CRS (Ham Veri Korunur) | Analiz CRS (Metrik 3B) | Yayın CRS (GeoServer) |
| :--- | :--- | :--- | :--- |
| Gabar (Sentetik) | `EPSG:23038` (ED50 / UTM 38N) | `EPSG:5258` (TUREF / TM42) | `EPSG:4326` |
| Batman (Sentetik) | `EPSG:23037` (ED50 / UTM 37N) | `EPSG:5258` (TUREF / TM42) | `EPSG:4326` |
| Adıyaman (Sentetik) | `EPSG:23037` (ED50 / UTM 37N) | `EPSG:5257` (TUREF / TM39) | `EPSG:4326` |
| Trakya Doğal Gaz (Sentetik) | `EPSG:23035` (ED50 / UTM 35N) | `EPSG:5253` (TUREF / TM27) | `EPSG:4326` |
| Volve (Açık Veri) | `EPSG:23031` (ED50 / UTM 31N) | `EPSG:25831` (ETRS89 / UTM 31N) | `EPSG:4326` |

- Kaynak ham koordinatlar (`raw_x`, `raw_y`, `raw_srid`) asla silinmez.
- Dönüşüm sırasında `pyproj` boru hattı açıklaması, meridyen yakınsaması (`grid_convergence_deg`) ve iki dönüşüm yöntemi arasındaki sapma (`audit.crs_verification_log`) otomatik kaydedilir.

---

## 3. Veritabanı Yönetimi ve Kurumsal Federasyon

- **Çoklu RDBMS Federasyonu (`--profile federation`):**
  - **MS SQL Server / Azure SQL Edge:** `tds_fdw` yabancı veri sarmalayıcısı (`federation.mssql_rig_daily_cost`) üzerinden canlı kule günlük maliyet verisi okunur.
  - **Oracle Free 23ai:** `oracledb` Thin Mode adaptörüyle `WELL_MASTER` ruhsat ve AFE bütçe verisi senkronize edilir.
  - **Birleşik Görünüm:** `federation.v_npt_financial_impact` üç veritabanının verisini tek SQL görünümünde birleştirir.
- **Satır Bazlı Güvenlik (RLS):** `core.drilling_events` üzerinde `role_merkez_muhendis`, `role_batman_bolge` ve `role_adiyaman_bolge` politikaları bölge izolasyonu sağlar (`db/migrations/005_rls_security.sql`).
- **Yedekleme (`pgBackRest`):** Özel multi-arch (`arm64` + `amd64`) `postgres:16-bookworm` imajında kurulu `pgBackRest` ile stanza yönetimi ve tam/artımlı yedekleme desteklenir.
- **GeoServer Yayın İzolasyonu:** Çekirdek tablolar çoklu SRID'li 3B sütunlar içerdiğinden, GeoServer yalnızca tek tip `EPSG:4326` geometri sunan `core.v_gs_*` görünümlerini (`db/migrations/008_geoserver_views.sql`) ve parametreli `plan_risk_events` SQL View katmanını yayınlar.

---

## 4. Adaptör ve Veri Kalite Kapıları

Tüm veri kaynakları `etl/src/adapters/base.py` içindeki `WellDataAdapter` sözleşmesini uygular. Yeni bir kurumsal DDR formatı eklendiğinde çekirdek şema ve sorgular değişmez; yalnızca yeni bir adaptör yazılır.

Yükleme öncesi her kayıt `etl/src/quality/checks.py` kapılarından geçer (monoton artan MD, açı sınırları, fiziksel DLS kontrolü, olay derinliğinin yörünge aralığında olması, dönüşüm sonrası saha bounding box kontrolü). Reddedilen kayıtlar `audit.etl_rejections` tablosuna gerekçesiyle kaydedilir.
