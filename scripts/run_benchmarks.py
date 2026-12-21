"""3B N-Boyutlu GiST İndeks (gist_geometry_ops_nd) Benchmark Betiği.

Geçici bir test tablosunda 500.000 adet 3B PointZM sondaj olayı oluşturur;
indekssiz (Seq Scan) ve 3B GiST indeksli (Index Scan) sorgu sürelerini
`EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` ile ölçer ve Markdown raporu üretir.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import psycopg

from etl.src.config import settings


ROW_COUNT = int(os.getenv("BENCHMARK_ROWS", "500000"))


def run_benchmark() -> dict:
    with psycopg.connect(settings.pg_dsn) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            print(f"[Benchmark] {ROW_COUNT:,} adet 3B PointZM olayı üretiliyor...")
            cur.execute("DROP TABLE IF EXISTS audit.bench_events_3d;")
            cur.execute(
                """
                CREATE UNLOGGED TABLE audit.bench_events_3d AS
                SELECT
                    g AS event_id,
                    (1 + (g %% 3)) AS field_id,
                    ST_SetSRID(
                        ST_MakePoint(
                            500000.0 + (random() * 60000.0),
                            4150000.0 + (random() * 60000.0),
                            -500.0 - (random() * 3000.0),
                            500.0 + (random() * 3500.0)
                        ),
                        5258
                    )::GEOMETRY(PointZM, 5258) AS geom_3d
                FROM generate_series(1, %s) AS g;
                """,
                (ROW_COUNT,),
            )
            cur.execute("ANALYZE audit.bench_events_3d;")

            query = """
                EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)
                SELECT event_id
                FROM audit.bench_events_3d
                WHERE ST_3DDWithin(
                    geom_3d,
                    ST_SetSRID(ST_MakePoint(530000.0, 4180000.0, -2000.0, 2500.0), 5258),
                    1000.0
                )
                  AND ABS(ST_Z(geom_3d) - (-2000.0)) <= 50.0;
            """

            # 1) İndekssiz ölçüm (Seq Scan)
            cur.execute(query)
            no_idx_row = cur.fetchone()
            assert no_idx_row is not None
            no_idx_plan = no_idx_row[0][0]
            no_idx_ms = float(no_idx_plan["Execution Time"])

            # 2) N-Boyutlu 3B GiST İndeks oluşturma
            print("[Benchmark] gist_geometry_ops_nd 3B indeks oluşturuluyor...")
            cur.execute(
                "CREATE INDEX idx_bench_3d_nd ON audit.bench_events_3d USING GIST (geom_3d gist_geometry_ops_nd);"
            )
            cur.execute("ANALYZE audit.bench_events_3d;")

            # 3) 3B GiST İndeksli ölçüm
            cur.execute(query)
            idx_row = cur.fetchone()
            assert idx_row is not None
            idx_plan = idx_row[0][0]
            idx_ms = float(idx_plan["Execution Time"])

            speedup = round(no_idx_ms / idx_ms, 1) if idx_ms > 0 else 0.0
            cur.execute("DROP TABLE IF EXISTS audit.bench_events_3d;")

            result = {
                "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "row_count": ROW_COUNT,
                "seq_scan_ms": round(no_idx_ms, 2),
                "gist_nd_index_ms": round(idx_ms, 2),
                "speedup_x": speedup,
            }

            report_dir = Path("/app/benchmarks") if Path("/app/benchmarks").exists() else Path("docs/benchmarks")
            report_dir.mkdir(parents=True, exist_ok=True)
            md_path = report_dir / "postgis_3d_benchmark.md"
            md_path.write_text(
                f"""# PostGIS 3B N-Boyutlu GiST İndeks Benchmark Raporu

- **Tarih (UTC):** `{result["timestamp"]}`
- **Test Satır Sayısı:** `{ROW_COUNT:,}` adet `POINT ZM` (EPSG:5258 — TUREF TM42)
- **Sorgu:** `ST_3DDWithin(..., 1000m)` + `ABS(ΔZ) <= 50m`

| Senaryo | Yürütme Süresi (ms) | Hızlanma |
| :--- | :---: | :---: |
| İndekssiz (`Seq Scan`) | **{result["seq_scan_ms"]} ms** | 1.0x |
| 3B GiST (`gist_geometry_ops_nd`) | **{result["gist_nd_index_ms"]} ms** | **{result["speedup_x"]}x** |
""",
                encoding="utf-8",
            )
            print(json.dumps(result, indent=2))
            return result


if __name__ == "__main__":
    run_benchmark()
