# Sondaj Hafızası — Çalışma ve Mülakat Hazırlık Rehberi

Bu rehber, projeyi baştan sona sindirmen ve teknik mülakatta her soruyu özgüvenle, mühendislik temeliyle yanıtlaman için 5 günlük pratik bir çalışma sırası sunar.

---

## 1. Gün — Veri Modeli ve PostGIS 3B Çekirdeğini Öğren

**Okunacak dosyalar:**
1. `db/migrations/002_core_tables.sql`
2. `db/migrations/003_indexes_and_constraints.sql`
3. `db/migrations/004_risk_analysis_functions.sql`

**Kendine sorabilmen gereken 4 soru:**
- *Neden `Z = -TVDSS` kullandım, `TVD` değil?*  
  Kara sahasında (ör. Gabar) iki kule arasında 250 m rakım farkı olabilir. TVD kule masasından ölçülür; TVDSS deniz seviyesinden ölçülür. `Z = -TVDSS` sayesinde iki farklı tepedeki kule aynı yeraltı formasyonunu aynı Z kotunda görür.
- *PostGIS `LINESTRING ZM`'de `M` ekseni ne işe yarıyor?*  
  `M = MD` (ölçülen derinlik). Günlük sondaj raporunda "2.345 m'de kayıp sirkülasyon" yazıyor; `ST_LocateAlong(geom_zm, 2345)` ile 3B koordinat otomatik enterpole edilir.
- *Neden standart 2B GiST değil `gist_geometry_ops_nd` kullandım?*  
  Standart GiST yalnızca X-Y'yi indeksler, Z'yi görmez. `gist_geometry_ops_nd` 3B/4B bounding box oluşturarak `ST_3DDWithin` sorgularını hızlandırır.
- *Neden tek başına `ST_3DDWithin(..., 1500)` yetmez?*  
  Çünkü 1.500 m yarıçaplı bir küre, 1.400 m yukarıdaki tamamen farklı bir formasyondaki olayı da yakalar. Bu yüzden önce `ST_3DDWithin` ile indeksli kaba eleme yapıp, ardından yanal `ST_Distance <= 1500` ve düşey `ABS(ΔZ) <= 75` filtrelerini ayrı uyguladım.

---

## 2. Gün — CRS / Projeksiyon ve Minimum Eğrilik Matematiğini Öğren

**Okunacak dosyalar:**
1. `etl/src/geo/crs_manager.py`
2. `etl/src/geo/minimum_curvature.py`
3. `etl/tests/test_minimum_curvature.py`

**Mülakatta çok puan getiren 3 nokta:**
- Türkiye 7 tane 3° TUREF TM dilimine (`EPSG:5253`–`5259`) yayılır. Adıyaman `5257` (TM39), Batman/Gabar `5258` (TM42), Trakya `5253` (TM27)'dir.
- Eski arşiv/MAPEG/Volve verileri **ED50**'dedir (`23037`, `23038`, `23031`). Ham koordinatı ve kaynak SRID'i (`raw_x`, `raw_y`, `raw_srid`) asla silmeden dönüştürmek geri dönüşü en pahalı hatayı önler.
- Minimum Curvature hesabımı sadece kendi verimle değil, **bağımsız analitik çeyrek çember ($R = 2L/\pi$)** ve **WITSML 1.4.1 referans istasyonlarıyla** doğruladım.

---

## 3. Gün — Python ETL, Türkçe DDR Ayrıştırma ve Kalite Kapılarını Öğren

**Okunacak dosyalar:**
1. `etl/src/adapters/base.py` ve `etl/src/adapters/tpic_turkish_ddr.py`
2. `etl/src/nlp/ddr_event_extractor.py`
3. `etl/src/quality/checks.py`
4. `etl/src/loader.py`

**Anlatım cümlesi:**  
*"Gerçek kurum verisi geldiğinde veritabanı veya harita katmanı değişmez; `WellDataAdapter` arayüzünden yeni bir adaptör yazılır. Kirli kayıtlar (ters MD, kapsam dışı derinlik, X/Y yer değişmiş koordinat) sessizce yutulmaz, `audit.etl_rejections` tablosuna gerekçesiyle düşer."*

---

## 4. Gün — DBA Yönetimi (RLS, pgBackRest, Federasyon) ve GeoServer

**Okunacak dosyalar:**
1. `db/migrations/005_rls_security.sql`
2. `db/migrations/006_federation_fdw.sql`
3. `db/migrations/008_geoserver_views.sql`
4. `docker/geoserver/bootstrap_geoserver.py` ve `styles/npt_heatmap.sld`

**Canlı `psql` ile göstereceğin 2 etkileyici komut:**

```sql
-- 1) Satır Bazlı Güvenlik (RLS) Kanıtı
SET ROLE role_adiyaman_bolge;
SELECT f.region_code, COUNT(*)
FROM core.drilling_events e JOIN core.fields f USING (field_id)
GROUP BY 1;
-- Yalnızca ADIYAMAN satırları döner!
RESET ROLE;

-- 2) 3B İndeks Kanıtı
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM core.analyze_planned_well_risk(1, 1500, 75, 25, 200);
```

---

## 5. Gün — .NET 8 API, Web Arayüzü ve 5 Dakikalık Demo Provası

**Okunacak dosyalar:**
1. `src/SondajHafizasi.Api/Program.cs` ve `Services/DrillingRepository.cs`
2. `src/web/js/app.js`
3. `docker-compose.yml`

**Demo sırasını sesli 2 kez prova et:**
1. Tarayıcıda `http://localhost:3000` → Gabar sahası (`EPSG:5258`) ve Volve (`EPSG:25831`) arasında geçiş yap.
2. Yanal yarıçapı ve TVDSS penceresini değiştir → risk profilinin ve haritadaki olayların anlık değiştiğini göster.
3. Bir olaya tıkla → ham Türkçe DDR metnini ve yanal/düşey mesafeyi göster.
4. GeoServer WMS Isı Haritası anahtarını aç.
5. Terminalde `make test` ve `docs/benchmarks/postgis_3d_benchmark.md` sonuçlarını göster.
