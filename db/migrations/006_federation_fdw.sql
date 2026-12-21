-- ============================================================================
-- 006: MS SQL Server Federasyonu (tds_fdw) ve Maliyet Etki Görünümü
-- Not: Yalnızca `--profile federation` aktifken `make federation-init` ile çalışır.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS tds_fdw;

DROP SERVER IF EXISTS mssql_rig_erp CASCADE;

CREATE SERVER mssql_rig_erp
    FOREIGN DATA WRAPPER tds_fdw
    OPTIONS (
        servername 'mssql',
        port '1433',
        database 'RigOpsERP',
        tds_version '7.4'
    );

CREATE USER MAPPING FOR postgres
    SERVER mssql_rig_erp
    OPTIONS (
        username 'sa',
        password 'MssqlStrong!Pass2026'
    );

CREATE FOREIGN TABLE federation.mssql_rig_daily_cost (
    rig_code        VARCHAR(32),
    well_uwi        VARCHAR(64),
    day_rate_usd    NUMERIC(12,2),
    rig_hp          INTEGER,
    rig_contractor  VARCHAR(64)
)
SERVER mssql_rig_erp
OPTIONS (schema_name 'dbo', table_name 'RigDailyCosts');

-- Birleşik Görünüm: PostGIS 3B NPT Olayları + MSSQL Kule Günlük Ücreti + Oracle Bütçe
CREATE OR REPLACE VIEW federation.v_npt_financial_impact AS
SELECT
    f.field_code,
    f.name                                                           AS field_name,
    w.uwi,
    w.well_name,
    e.event_type,
    e.formation_name,
    COUNT(*)                                                         AS event_count,
    ROUND(SUM(e.npt_hours)::numeric, 2)                              AS total_npt_hours,
    r.rig_code,
    r.day_rate_usd,
    ROUND(((SUM(e.npt_hours) / 24.0) * COALESCE(r.day_rate_usd, 35000))::numeric, 2)
                                                                     AS estimated_npt_cost_usd,
    om.afe_budget_usd,
    om.license_no
FROM core.drilling_events e
JOIN core.wellbores wb ON wb.wellbore_id = e.wellbore_id
JOIN core.wells w      ON w.well_id = wb.well_id
JOIN core.fields f     ON f.field_id = w.field_id
LEFT JOIN federation.mssql_rig_daily_cost r ON r.well_uwi = w.uwi
LEFT JOIN federation.oracle_well_master om  ON om.uwi = w.uwi
GROUP BY f.field_code, f.name, w.uwi, w.well_name, e.event_type, e.formation_name,
         r.rig_code, r.day_rate_usd, om.afe_budget_usd, om.license_no
ORDER BY estimated_npt_cost_usd DESC;
