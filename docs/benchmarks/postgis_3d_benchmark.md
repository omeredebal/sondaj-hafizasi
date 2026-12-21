# PostGIS 3B N-Boyutlu GiST İndeks Benchmark Raporu

- **Tarih (UTC):** `2026-12-21T19:51:33.642850Z`
- **Test Satır Sayısı:** `500,000` adet `POINT ZM` (EPSG:5258 — TUREF TM42)
- **Sorgu:** `ST_3DDWithin(..., 1000m)` + `ABS(ΔZ) <= 50m`

| Senaryo | Yürütme Süresi (ms) | Hızlanma |
| :--- | :---: | :---: |
| İndekssiz (`Seq Scan`) | **77.34 ms** | 1.0x |
| 3B GiST (`gist_geometry_ops_nd`) | **1.22 ms** | **63.2x** |
