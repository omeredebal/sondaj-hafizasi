-- ============================================================================
-- 004: Çekirdek 3B Mekânsal Fonksiyonlar ve Risk Analizi Motoru
-- ============================================================================

-- 1. Ölçülen Derinlik (MD) değerini kuyu yörüngesinde 3B PointZM'ye çevirir
CREATE OR REPLACE FUNCTION core.locate_event_on_trajectory(
    p_wellbore_id INTEGER,
    p_md_m        DOUBLE PRECISION
)
RETURNS TABLE (
    analysis_srid INTEGER,
    geom_3d       GEOMETRY(PointZM),
    geom_2d_4326  GEOMETRY(Point, 4326),
    tvdss_m       DOUBLE PRECISION
)
LANGUAGE sql
STABLE
AS $$
WITH located AS (
    SELECT
        t.analysis_srid,
        (ST_Dump(ST_LocateAlong(t.geom_zm, p_md_m))).geom AS pt_zm
    FROM core.trajectories t
    WHERE t.wellbore_id = p_wellbore_id
      AND p_md_m BETWEEN t.min_md_m AND t.max_md_m
    LIMIT 1
)
SELECT
    l.analysis_srid,
    ST_SetSRID(l.pt_zm, l.analysis_srid)::GEOMETRY(PointZM)                 AS geom_3d,
    ST_Transform(ST_Force2D(ST_SetSRID(l.pt_zm, l.analysis_srid)), 4326)    AS geom_2d_4326,
    (-ST_Z(l.pt_zm))::DOUBLE PRECISION                                      AS tvdss_m
FROM located l;
$$;


-- 2. Planlanan Kuyu İçin Anizotropik 3B Offset Risk Raporu
--    Aşama 1: ST_3DDWithin -> gist_geometry_ops_nd n-boyutlu indeksini kullanır
--    Aşama 2: Yanal mesafe (ST_Distance 2B) ve Düşey pencere (ABS(ΔZ)) ayrı filtrelenir
CREATE OR REPLACE FUNCTION core.analyze_planned_well_risk(
    p_plan_id             INTEGER,
    p_horizontal_radius_m DOUBLE PRECISION DEFAULT 1500.0,
    p_vertical_window_m   DOUBLE PRECISION DEFAULT 75.0,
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
    SELECT
        pw.plan_id,
        pw.field_id,
        pw.analysis_srid,
        pw.geom_zm,
        pw.min_md_m,
        pw.max_md_m
    FROM core.planned_wells pw
    WHERE pw.plan_id = p_plan_id
),
sampled_points AS (
    SELECT
        p.field_id,
        p.analysis_srid,
        md_val::DOUBLE PRECISION AS plan_md_m,
        ST_SetSRID((ST_Dump(ST_LocateAlong(p.geom_zm, md_val::DOUBLE PRECISION))).geom, p.analysis_srid) AS plan_pt_zm
    FROM plan p,
         LATERAL generate_series(
             CEIL(p.min_md_m)::INTEGER,
             FLOOR(p.max_md_m)::INTEGER,
             GREATEST(p_md_step_m::INTEGER, 5)
         ) AS md_val
),
matched_events AS (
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
     AND e.analysis_srid = sp.analysis_srid
     AND ST_3DDWithin(
             e.geom_3d,
             sp.plan_pt_zm,
             GREATEST(p_horizontal_radius_m, p_vertical_window_m)
         )
    WHERE ST_Distance(e.geom_3d, sp.plan_pt_zm) <= p_horizontal_radius_m
      AND ABS(ST_Z(e.geom_3d) - ST_Z(sp.plan_pt_zm)) <= p_vertical_window_m
    ORDER BY e.event_id, ST_Distance(e.geom_3d, sp.plan_pt_zm) ASC
)
SELECT
    (FLOOR(me.plan_tvdss_m / p_depth_bin_m) * p_depth_bin_m)::DOUBLE PRECISION       AS tvdss_bin_start_m,
    ((FLOOR(me.plan_tvdss_m / p_depth_bin_m) + 1) * p_depth_bin_m)::DOUBLE PRECISION AS tvdss_bin_end_m,
    me.formation_name::VARCHAR                                                       AS formation_name,
    me.event_type::VARCHAR                                                           AS event_type,
    COUNT(DISTINCT me.wellbore_id)                                                   AS offset_well_count,
    COUNT(*)                                                                         AS event_count,
    ROUND(SUM(me.npt_hours)::numeric, 2)::DOUBLE PRECISION                           AS total_npt_hours,
    ROUND(AVG(me.npt_hours)::numeric, 2)::DOUBLE PRECISION                           AS avg_npt_hours,
    ROUND(MIN(me.horizontal_dist_m)::numeric, 1)::DOUBLE PRECISION                   AS min_horizontal_dist_m,
    (ARRAY['LOW','MEDIUM','HIGH','CRITICAL'])[
        MAX(CASE me.severity
            WHEN 'LOW' THEN 1
            WHEN 'MEDIUM' THEN 2
            WHEN 'HIGH' THEN 3
            ELSE 4
        END)
    ]::VARCHAR                                                                       AS max_severity,
    -- 0-100 arası şeffaf, monoton artan bileşik risk indeksi
    ROUND((
        100.0 * (
            1.0 - EXP(-(
                COUNT(*) * 15.0
                + COALESCE(SUM(me.npt_hours), 0) * 0.8
                + (1.0 - LEAST(MIN(me.horizontal_dist_m) / NULLIF(p_horizontal_radius_m, 0), 1.0)) * 25.0
            ) / 75.0)
        )
    )::numeric, 1)::DOUBLE PRECISION                                                 AS risk_score
FROM matched_events me
GROUP BY 1, 2, 3, 4
ORDER BY risk_score DESC, tvdss_bin_start_m ASC;
$$;


-- 3. Planlanan Kuyuya Eşleşen Komşu Risk Olaylarını Ayrıntılı Liste Olarak Döndürür (Harita / GeoJSON)
CREATE OR REPLACE FUNCTION core.get_planned_well_risk_events(
    p_plan_id             INTEGER,
    p_horizontal_radius_m DOUBLE PRECISION DEFAULT 1500.0,
    p_vertical_window_m   DOUBLE PRECISION DEFAULT 75.0,
    p_md_step_m           DOUBLE PRECISION DEFAULT 25.0
)
RETURNS TABLE (
    event_id          BIGINT,
    well_name         VARCHAR,
    wellbore_name     VARCHAR,
    report_date       DATE,
    md_start_m        DOUBLE PRECISION,
    tvdss_m           DOUBLE PRECISION,
    plan_md_m         DOUBLE PRECISION,
    plan_tvdss_m      DOUBLE PRECISION,
    horizontal_dist_m DOUBLE PRECISION,
    vertical_diff_m   DOUBLE PRECISION,
    iadc_code         VARCHAR,
    event_type        VARCHAR,
    severity          VARCHAR,
    npt_hours         DOUBLE PRECISION,
    formation_name    VARCHAR,
    raw_ddr_text      TEXT,
    lon               DOUBLE PRECISION,
    lat               DOUBLE PRECISION,
    is_synthetic      BOOLEAN
)
LANGUAGE sql
STABLE
AS $$
WITH plan AS (
    SELECT pw.plan_id, pw.field_id, pw.analysis_srid, pw.geom_zm, pw.min_md_m, pw.max_md_m
    FROM core.planned_wells pw
    WHERE pw.plan_id = p_plan_id
),
sampled_points AS (
    SELECT
        p.field_id,
        p.analysis_srid,
        md_val::DOUBLE PRECISION AS plan_md_m,
        ST_SetSRID((ST_Dump(ST_LocateAlong(p.geom_zm, md_val::DOUBLE PRECISION))).geom, p.analysis_srid) AS plan_pt_zm
    FROM plan p,
         LATERAL generate_series(
             CEIL(p.min_md_m)::INTEGER,
             FLOOR(p.max_md_m)::INTEGER,
             GREATEST(p_md_step_m::INTEGER, 5)
         ) AS md_val
)
SELECT DISTINCT ON (e.event_id)
    e.event_id,
    w.well_name,
    wb.wellbore_name,
    e.report_date,
    e.md_start_m,
    e.tvdss_m,
    sp.plan_md_m,
    (-ST_Z(sp.plan_pt_zm))::DOUBLE PRECISION AS plan_tvdss_m,
    ROUND(ST_Distance(e.geom_3d, sp.plan_pt_zm)::numeric, 1)::DOUBLE PRECISION AS horizontal_dist_m,
    ROUND(ABS(ST_Z(e.geom_3d) - ST_Z(sp.plan_pt_zm))::numeric, 1)::DOUBLE PRECISION AS vertical_diff_m,
    e.iadc_code,
    e.event_type,
    e.severity,
    e.npt_hours,
    COALESCE(e.formation_name, 'BİLİNMİYOR')::VARCHAR AS formation_name,
    e.raw_ddr_text,
    ST_X(e.geom_2d_4326) AS lon,
    ST_Y(e.geom_2d_4326) AS lat,
    e.is_synthetic
FROM sampled_points sp
JOIN core.drilling_events e
  ON e.field_id = sp.field_id
 AND e.analysis_srid = sp.analysis_srid
 AND ST_3DDWithin(e.geom_3d, sp.plan_pt_zm, GREATEST(p_horizontal_radius_m, p_vertical_window_m))
JOIN core.wellbores wb ON wb.wellbore_id = e.wellbore_id
JOIN core.wells w      ON w.well_id = wb.well_id
WHERE ST_Distance(e.geom_3d, sp.plan_pt_zm) <= p_horizontal_radius_m
  AND ABS(ST_Z(e.geom_3d) - ST_Z(sp.plan_pt_zm)) <= p_vertical_window_m
ORDER BY e.event_id, ST_Distance(e.geom_3d, sp.plan_pt_zm) ASC;
$$;


-- 4. Faz 3 (Opsiyonel) — Canlı Matkap İleri Bakış (Lookahead) Uyarı Kontrolü
CREATE OR REPLACE FUNCTION core.check_bit_proximity_alerts(
    p_wellbore_id         INTEGER,
    p_current_bit_md_m    DOUBLE PRECISION,
    p_lookahead_m         DOUBLE PRECISION DEFAULT 50.0,
    p_horizontal_radius_m DOUBLE PRECISION DEFAULT 1000.0,
    p_vertical_window_m   DOUBLE PRECISION DEFAULT 40.0
)
RETURNS TABLE (
    matched_event_id  BIGINT,
    offset_well_name  VARCHAR,
    event_type        VARCHAR,
    severity          VARCHAR,
    formation_name    VARCHAR,
    npt_hours         DOUBLE PRECISION,
    horizontal_dist_m DOUBLE PRECISION,
    vertical_diff_m   DOUBLE PRECISION,
    target_tvdss_m    DOUBLE PRECISION
)
LANGUAGE sql
STABLE
AS $$
WITH target_pt AS (
    SELECT
        t.field_id,
        t.analysis_srid,
        ST_SetSRID(
            (ST_Dump(ST_LocateAlong(t.geom_zm, LEAST(p_current_bit_md_m + p_lookahead_m, t.max_md_m)))).geom,
            t.analysis_srid
        ) AS bit_pt_zm
    FROM core.trajectories t
    WHERE t.wellbore_id = p_wellbore_id
    LIMIT 1
)
SELECT
    e.event_id AS matched_event_id,
    w.well_name AS offset_well_name,
    e.event_type,
    e.severity,
    COALESCE(e.formation_name, 'BİLİNMİYOR')::VARCHAR AS formation_name,
    e.npt_hours,
    ROUND(ST_Distance(e.geom_3d, tp.bit_pt_zm)::numeric, 1)::DOUBLE PRECISION AS horizontal_dist_m,
    ROUND(ABS(ST_Z(e.geom_3d) - ST_Z(tp.bit_pt_zm))::numeric, 1)::DOUBLE PRECISION AS vertical_diff_m,
    (-ST_Z(tp.bit_pt_zm))::DOUBLE PRECISION AS target_tvdss_m
FROM target_pt tp
JOIN core.drilling_events e
  ON e.field_id = tp.field_id
 AND e.analysis_srid = tp.analysis_srid
 AND e.wellbore_id <> p_wellbore_id
 AND ST_3DDWithin(e.geom_3d, tp.bit_pt_zm, GREATEST(p_horizontal_radius_m, p_vertical_window_m))
JOIN core.wellbores wb ON wb.wellbore_id = e.wellbore_id
JOIN core.wells w      ON w.well_id = wb.well_id
WHERE ST_Distance(e.geom_3d, tp.bit_pt_zm) <= p_horizontal_radius_m
  AND ABS(ST_Z(e.geom_3d) - ST_Z(tp.bit_pt_zm)) <= p_vertical_window_m
ORDER BY e.npt_hours DESC, horizontal_dist_m ASC
LIMIT 10;
$$;
