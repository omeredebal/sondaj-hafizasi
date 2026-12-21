"""Sondaj Hafızası Ana ETL Yükleyicisi (PostGIS 3B LINESTRING ZM + ST_LocateAlong).

Akış:
  1. Volve WITSML + Türkiye Sentetik (Türkçe DDR) adaptörlerini okur.
  2. ED50 -> ETRS89/TUREF CRS dönüşümünü ve meridyen yakınsamasını hesaplar.
  3. Veri kalite kapılarından geçirir (hatalıları audit.etl_rejections'a yazar).
  4. Minimum Curvature ile 3B yörüngeyi hesaplar, `LINESTRING ZM` olarak yükler.
  5. DDR satırlarından olayları çıkarıp `core.locate_event_on_trajectory` ile
     gerçek 3B `POINT ZM` noktalarına dönüştürür.
  6. Planlanan kuyuları yükler ve (aktifse) Oracle WELL_MASTER'ı senkronize eder.
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Dict, List, Optional

import psycopg

from etl.src.adapters.base import AdapterPayload, FieldRecord, FormationTopRecord
from etl.src.adapters.oracle_master import sync_oracle_well_master
from etl.src.adapters.tpic_turkish_ddr import TpicTurkishDdrAdapter
from etl.src.adapters.volve_witsml import VolveWitsmlAdapter
from etl.src.config import settings
from etl.src.geo.crs_manager import compare_ed50_transformations, transform_point
from etl.src.geo.minimum_curvature import build_linestring_zm_wkt, compute_minimum_curvature
from etl.src.nlp.ddr_event_extractor import extract_drilling_event
from etl.src.quality.checks import (
    validate_computed_trajectory,
    validate_event_depth,
    validate_geographic_bounds,
    validate_survey_stations,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger("sondaj.etl")


def _fetchone_int(cur: psycopg.Cursor) -> int:
    row = cur.fetchone()
    if row is None:
        raise RuntimeError("Beklenen RETURNING satırı dönmedi.")
    return int(row[0])


def _find_formation_at_md(
    formations: List[FormationTopRecord], md_m: float
) -> Optional[str]:
    for ft in sorted(formations, key=lambda x: x.top_md_m):
        base = ft.base_md_m if ft.base_md_m is not None else 1e9
        if ft.top_md_m <= md_m < base:
            return ft.formation_name
    return None


def _log_rejection(
    cur: psycopg.Cursor,
    run_id: str,
    source: str,
    record_key: str,
    rule_name: str,
    reason: str,
    payload: dict,
) -> None:
    cur.execute(
        """
        INSERT INTO audit.etl_rejections
            (pipeline_run, source_file, record_key, rule_name, reason, raw_payload)
        VALUES (%s, %s, %s, %s, %s, %s::jsonb)
        """,
        (run_id, source, record_key, rule_name, reason, json.dumps(payload, ensure_ascii=False)),
    )


def load_payload(conn: psycopg.Connection, payload: AdapterPayload, source_label: str) -> Dict[str, int]:
    run_id = f"run-{uuid.uuid4().hex[:8]}"
    stats = {"fields": 0, "wells": 0, "events": 0, "planned": 0, "rejected": 0}
    field_map: Dict[str, FieldRecord] = {}
    field_id_map: Dict[str, int] = {}

    with conn.cursor() as cur:
        # 1. Sahalar
        for f in payload.fields:
            field_map[f.field_code] = f
            cur.execute(
                """
                INSERT INTO core.fields
                    (field_code, name, country_code, region_code, analysis_srid,
                     center_lon, center_lat, description, is_synthetic)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (field_code) DO UPDATE SET
                    name = EXCLUDED.name,
                    region_code = EXCLUDED.region_code,
                    analysis_srid = EXCLUDED.analysis_srid,
                    description = EXCLUDED.description
                RETURNING field_id
                """,
                (
                    f.field_code,
                    f.name,
                    f.country_code,
                    f.region_code,
                    f.analysis_srid,
                    f.center_lon,
                    f.center_lat,
                    f.description,
                    f.is_synthetic,
                ),
            )
            field_id_map[f.field_code] = _fetchone_int(cur)
            stats["fields"] += 1

        # 2. Kuyular, 3B Yörüngeler, Formasyonlar ve DDR Olayları
        crs_logged_pairs = set()
        for w in payload.wells:
            fld = field_map[w.field_code]
            field_id = field_id_map[w.field_code]

            # Veri kalite kapısı: sapma istasyonları
            station_issues = validate_survey_stations(w.stations)
            rejects = [i for i in station_issues if i.severity == "REJECT"]
            if rejects:
                for iss in rejects:
                    _log_rejection(cur, run_id, source_label, w.uwi, iss.rule_name, iss.reason, {"well": w.well_name})
                    stats["rejected"] += 1
                continue

            # CRS dönüşümü (ED50 -> yerel TUREF / ETRS89 analiz SRID)
            tr = transform_point(w.raw_x, w.raw_y, w.raw_srid, fld.analysis_srid)
            bbox_issue = validate_geographic_bounds(tr.lon_4326, tr.lat_4326, fld.expected_bbox)
            if bbox_issue:
                _log_rejection(
                    cur, run_id, source_label, w.uwi, bbox_issue.rule_name, bbox_issue.reason,
                    {"raw_x": w.raw_x, "raw_y": w.raw_y, "raw_srid": w.raw_srid},
                )
                stats["rejected"] += 1
                continue

            # Her (raw_srid, analysis_srid) çifti için bir CRS dönüşüm doğrulama satırı kaydet
            pair_key = (w.raw_srid, fld.analysis_srid)
            if pair_key not in crs_logged_pairs:
                diff = compare_ed50_transformations(w.raw_x, w.raw_y, w.raw_srid, fld.analysis_srid)
                cur.execute(
                    """
                    INSERT INTO audit.crs_verification_log
                        (source_srid, target_srid, control_point, delta_easting_m, delta_northing_m, radial_diff_m, notes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        w.raw_srid,
                        fld.analysis_srid,
                        w.well_name,
                        diff["delta_easting_m"],
                        diff["delta_northing_m"],
                        diff["radial_diff_m"],
                        f"Primary: {diff['primary_pipeline']} | Alt: {diff['secondary_pipeline']}",
                    ),
                )
                crs_logged_pairs.add(pair_key)

            # Minimum Eğrilik hesabı (Grid Convergence düzeltmeli)
            computed = compute_minimum_curvature(
                w.stations,
                rkb_elevation_m=w.rkb_elevation_m,
                grid_convergence_deg=tr.grid_convergence_deg,
            )
            for warn in validate_computed_trajectory(computed):
                logger.warning("[%s] %s: %s", w.well_name, warn.rule_name, warn.reason)

            # Kuyu kaydı (idempotent upsert)
            cur.execute(
                """
                INSERT INTO core.wells (
                    field_id, uwi, well_name, operator_name, rig_code,
                    rkb_elevation_m, ground_elevation_m, raw_srid, raw_x, raw_y,
                    analysis_srid, proj_pipeline_used, crs_accuracy_m, grid_convergence_deg,
                    surface_geom_local, surface_geom_4326, is_synthetic
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    ST_SetSRID(ST_MakePoint(%s, %s, %s), %s),
                    ST_SetSRID(ST_MakePoint(%s, %s), 4326),
                    %s
                )
                ON CONFLICT (uwi) DO UPDATE SET
                    well_name = EXCLUDED.well_name,
                    rig_code = EXCLUDED.rig_code,
                    surface_geom_local = EXCLUDED.surface_geom_local,
                    surface_geom_4326 = EXCLUDED.surface_geom_4326
                RETURNING well_id
                """,
                (
                    field_id, w.uwi, w.well_name, w.operator_name, w.rig_code,
                    w.rkb_elevation_m, w.ground_elevation_m, w.raw_srid, w.raw_x, w.raw_y,
                    fld.analysis_srid, tr.pipeline_description, tr.estimated_accuracy_m, tr.grid_convergence_deg,
                    tr.target_x, tr.target_y, w.rkb_elevation_m, fld.analysis_srid,
                    tr.lon_4326, tr.lat_4326,
                    w.is_synthetic,
                ),
            )
            well_id = _fetchone_int(cur)

            # Wellbore
            cur.execute(
                """
                INSERT INTO core.wellbores (well_id, wellbore_name, td_md_m, spud_date, completion_date)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (well_id, wellbore_name) DO UPDATE SET
                    td_md_m = EXCLUDED.td_md_m
                RETURNING wellbore_id
                """,
                (well_id, w.wellbore_name, computed[-1].md_m, w.spud_date, w.completion_date),
            )
            wellbore_id = _fetchone_int(cur)

            # Tekrarlı yüklemelerde temizlik
            cur.execute("DELETE FROM core.survey_stations WHERE wellbore_id = %s", (wellbore_id,))
            cur.execute("DELETE FROM core.trajectories WHERE wellbore_id = %s", (wellbore_id,))
            cur.execute("DELETE FROM core.formation_tops WHERE wellbore_id = %s", (wellbore_id,))
            cur.execute("DELETE FROM core.drilling_events WHERE wellbore_id = %s", (wellbore_id,))

            # Sapma istasyonları
            for st in computed:
                cur.execute(
                    """
                    INSERT INTO core.survey_stations
                        (wellbore_id, md_m, inclination_deg, azimuth_deg, tvd_m, tvdss_m,
                         north_offset_m, east_offset_m, dls_deg_30m)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        wellbore_id, st.md_m, st.inc_deg, st.azi_deg, st.tvd_m, st.tvdss_m,
                        st.north_m, st.east_m, st.dls_deg_30m,
                    ),
                )

            # 3B LINESTRING ZM Yörüngesi
            wkt_zm = build_linestring_zm_wkt(computed, tr.target_x, tr.target_y)
            cur.execute(
                """
                INSERT INTO core.trajectories (
                    wellbore_id, field_id, analysis_srid, geom_zm, geom_2d_4326,
                    min_md_m, max_md_m, max_tvdss_m, max_dls_deg_30m, station_count
                )
                VALUES (
                    %s, %s, %s,
                    ST_SetSRID(ST_GeomFromText(%s), %s),
                    ST_Transform(ST_Force2D(ST_SetSRID(ST_GeomFromText(%s), %s)), 4326),
                    %s, %s, %s, %s, %s
                )
                """,
                (
                    wellbore_id, field_id, fld.analysis_srid,
                    wkt_zm, fld.analysis_srid,
                    wkt_zm, fld.analysis_srid,
                    computed[0].md_m, computed[-1].md_m,
                    max(s.tvdss_m for s in computed),
                    max(s.dls_deg_30m for s in computed),
                    len(computed),
                ),
            )

            # Formasyonlar
            for ft in w.formation_tops:
                cur.execute(
                    """
                    INSERT INTO core.formation_tops
                        (wellbore_id, formation_name, top_md_m, base_md_m, lithology)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (wellbore_id, ft.formation_name, ft.top_md_m, ft.base_md_m, ft.lithology),
                )

            # DDR Olayları -> ST_LocateAlong ile 3B PointZM yerleştirme
            min_md, max_md = computed[0].md_m, computed[-1].md_m
            for ddr in w.ddr_records:
                depth_err = validate_event_depth(ddr.md_start_m, min_md, max_md)
                if depth_err:
                    _log_rejection(
                        cur, run_id, source_label, f"{w.uwi}@{ddr.md_start_m}",
                        depth_err.rule_name, depth_err.reason, {"text": ddr.raw_text},
                    )
                    stats["rejected"] += 1
                    continue

                extracted = extract_drilling_event(
                    raw_text=ddr.raw_text,
                    iadc_code=ddr.iadc_code,
                    language_code=ddr.language_code,
                    npt_hours=ddr.npt_hours,
                )
                if not extracted:
                    continue

                formation_name = _find_formation_at_md(w.formation_tops, ddr.md_start_m)
                cur.execute(
                    """
                    INSERT INTO core.drilling_events (
                        wellbore_id, field_id, analysis_srid, report_date,
                        md_start_m, md_end_m, tvdss_m, iadc_code, event_type,
                        severity, npt_hours, mud_weight_sg, formation_name,
                        extraction_method, extraction_conf, raw_ddr_text,
                        language_code, geom_3d, geom_2d_4326, is_synthetic
                    )
                    SELECT
                        %s, %s, loc.analysis_srid, %s,
                        %s, %s, loc.tvdss_m, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, loc.geom_3d, loc.geom_2d_4326, %s
                    FROM core.locate_event_on_trajectory(%s, %s) AS loc
                    """,
                    (
                        wellbore_id, field_id, ddr.report_date,
                        ddr.md_start_m, ddr.md_end_m, extracted.iadc_code, extracted.event_type,
                        extracted.severity, ddr.npt_hours, ddr.mud_weight_sg, formation_name,
                        extracted.extraction_method, extracted.confidence, ddr.raw_text,
                        ddr.language_code, w.is_synthetic,
                        wellbore_id, ddr.md_start_m,
                    ),
                )
                stats["events"] += 1

            stats["wells"] += 1

        # 3. Örnek Planlanan Kuyular
        for p in payload.planned_wells:
            fld = field_map[p.field_code]
            field_id = field_id_map[p.field_code]
            tr = transform_point(p.raw_x, p.raw_y, p.raw_srid, fld.analysis_srid)
            computed = compute_minimum_curvature(
                p.stations, rkb_elevation_m=p.rkb_elevation_m, grid_convergence_deg=tr.grid_convergence_deg
            )
            wkt_zm = build_linestring_zm_wkt(computed, tr.target_x, tr.target_y)

            cur.execute("DELETE FROM core.planned_wells WHERE plan_name = %s", (p.plan_name,))
            cur.execute(
                """
                INSERT INTO core.planned_wells (
                    field_id, plan_name, description, rkb_elevation_m, analysis_srid,
                    geom_zm, geom_2d_4326, min_md_m, max_md_m
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    ST_SetSRID(ST_GeomFromText(%s), %s),
                    ST_Transform(ST_Force2D(ST_SetSRID(ST_GeomFromText(%s), %s)), 4326),
                    %s, %s
                )
                """,
                (
                    field_id, p.plan_name, p.description, p.rkb_elevation_m, fld.analysis_srid,
                    wkt_zm, fld.analysis_srid,
                    wkt_zm, fld.analysis_srid,
                    computed[0].md_m, computed[-1].md_m,
                ),
            )
            stats["planned"] += 1

    conn.commit()
    return stats


def main() -> None:
    logger.info("Sondaj Hafızası ETL başlatılıyor...")
    adapters = [
        ("VolveWitsml", VolveWitsmlAdapter(settings.data_dir / "sample")),
        ("TpicTurkishSynthetic", TpicTurkishDdrAdapter(settings.data_dir / "raw" / "turkey_synthetic" / "turkey_onshore_synthetic.json")),
    ]

    with psycopg.connect(settings.pg_dsn) as conn:
        for label, adapter in adapters:
            payload = adapter.load()
            stats = load_payload(conn, payload, source_label=label)
            logger.info("[%s] Yüklendi: %s", label, stats)

    sync_oracle_well_master()
    logger.info("ETL başarıyla tamamlandı.")


if __name__ == "__main__":
    main()
