-- ============================================================================
-- 008: GeoServer İçin Tek Geometri Sütunlu (EPSG:4326) Yayın Görünümleri
-- Neden? Çekirdek tablolarda çoklu SRID'li 3B (geom_zm / geom_3d) ve 2B (4326)
-- sütunları birlikte bulunur. GeoServer'a yalnızca tek tip EPSG:4326 geometri
-- sunarak WMS/WFS/MVT yayınını %100 kararlı hale getiriyoruz.
-- ============================================================================

CREATE OR REPLACE VIEW core.v_gs_wells AS
SELECT
    w.well_id,
    w.uwi,
    w.well_name,
    w.operator_name,
    w.rig_code,
    w.rkb_elevation_m,
    w.raw_srid,
    w.analysis_srid,
    w.is_synthetic,
    f.field_code,
    f.region_code,
    w.surface_geom_4326 AS geom
FROM core.wells w
JOIN core.fields f ON f.field_id = w.field_id;

CREATE OR REPLACE VIEW core.v_gs_trajectories AS
SELECT
    t.trajectory_id,
    wb.wellbore_name,
    w.well_name,
    f.field_code,
    t.analysis_srid,
    t.min_md_m,
    t.max_md_m,
    t.max_tvdss_m,
    t.max_dls_deg_30m,
    t.geom_2d_4326 AS geom
FROM core.trajectories t
JOIN core.wellbores wb ON wb.wellbore_id = t.wellbore_id
JOIN core.wells w      ON w.well_id = wb.well_id
JOIN core.fields f     ON f.field_id = t.field_id;

CREATE OR REPLACE VIEW core.v_gs_drilling_events AS
SELECT
    e.event_id,
    w.well_name,
    wb.wellbore_name,
    f.field_code,
    f.region_code,
    e.report_date,
    e.md_start_m,
    e.tvdss_m,
    e.iadc_code,
    e.event_type,
    e.severity,
    e.npt_hours,
    e.formation_name,
    e.language_code,
    e.is_synthetic,
    e.geom_2d_4326 AS geom
FROM core.drilling_events e
JOIN core.wellbores wb ON wb.wellbore_id = e.wellbore_id
JOIN core.wells w      ON w.well_id = wb.well_id
JOIN core.fields f     ON f.field_id = e.field_id;

CREATE OR REPLACE VIEW core.v_gs_planned_wells AS
SELECT
    pw.plan_id,
    f.field_code,
    pw.plan_name,
    pw.rkb_elevation_m,
    pw.analysis_srid,
    pw.min_md_m,
    pw.max_md_m,
    pw.geom_2d_4326 AS geom
FROM core.planned_wells pw
JOIN core.fields f ON f.field_id = pw.field_id;
