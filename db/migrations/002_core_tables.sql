-- ============================================================================
-- 002: Çekirdek Veri Modeli (3B LINESTRING ZM + Çoklu TUREF/UTM SRID)
-- ============================================================================

-- 1. Sahalar ve Havza Bazlı Metrik Analiz SRID'i
CREATE TABLE IF NOT EXISTS core.fields (
    field_id        SERIAL PRIMARY KEY,
    field_code      VARCHAR(32) NOT NULL UNIQUE,
    name            VARCHAR(120) NOT NULL,
    country_code    CHAR(2) NOT NULL DEFAULT 'TR',
    region_code     VARCHAR(32) NOT NULL,        -- RLS anahtarı: 'BATMAN', 'SIRNAK', 'ADIYAMAN', 'VOLVE'
    analysis_srid   INTEGER NOT NULL,            -- Batman/Gabar: 5258 (TM42), Adıyaman: 5257 (TM39), Volve: 25831
    center_lon      DOUBLE PRECISION NOT NULL,
    center_lat      DOUBLE PRECISION NOT NULL,
    description     TEXT,
    is_synthetic    BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Kuyular (Ham Koordinat + Kaynak SRID Asla Kaybedilmez)
CREATE TABLE IF NOT EXISTS core.wells (
    well_id              SERIAL PRIMARY KEY,
    field_id             INTEGER NOT NULL REFERENCES core.fields(field_id) ON DELETE RESTRICT,
    uwi                  VARCHAR(64) NOT NULL UNIQUE,
    well_name            VARCHAR(120) NOT NULL,
    operator_name        VARCHAR(80) NOT NULL,
    rig_code             VARCHAR(32),
    rkb_elevation_m      DOUBLE PRECISION NOT NULL,   -- Rotary Kelly Bushing kotu (MSL metre)
    ground_elevation_m   DOUBLE PRECISION,
    raw_srid             INTEGER NOT NULL,            -- Kaynak SRID (örn. 23031, 23037, 23038)
    raw_x                DOUBLE PRECISION NOT NULL,
    raw_y                DOUBLE PRECISION NOT NULL,
    analysis_srid        INTEGER NOT NULL,
    proj_pipeline_used   TEXT,
    crs_accuracy_m       DOUBLE PRECISION,
    grid_convergence_deg DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    surface_geom_local   GEOMETRY(PointZ) NOT NULL,
    surface_geom_4326    GEOMETRY(Point, 4326) NOT NULL,
    is_synthetic         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_wells_local_srid CHECK (ST_SRID(surface_geom_local) = analysis_srid)
);

-- 3. Kuyu Gövdeleri (Ana Kuyu & Sidetrack'ler)
CREATE TABLE IF NOT EXISTS core.wellbores (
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

-- 4. Sapma Ölçüm İstasyonları (Ham + Hesaplanan Minimum Curvature)
CREATE TABLE IF NOT EXISTS core.survey_stations (
    station_id      BIGSERIAL PRIMARY KEY,
    wellbore_id     INTEGER NOT NULL REFERENCES core.wellbores(wellbore_id) ON DELETE CASCADE,
    md_m            DOUBLE PRECISION NOT NULL CHECK (md_m >= 0),
    inclination_deg DOUBLE PRECISION NOT NULL CHECK (inclination_deg >= 0 AND inclination_deg <= 180),
    azimuth_deg     DOUBLE PRECISION NOT NULL CHECK (azimuth_deg >= 0 AND azimuth_deg <= 360),
    tvd_m           DOUBLE PRECISION NOT NULL,
    tvdss_m         DOUBLE PRECISION NOT NULL,
    north_offset_m  DOUBLE PRECISION NOT NULL,
    east_offset_m   DOUBLE PRECISION NOT NULL,
    dls_deg_30m     DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    UNIQUE (wellbore_id, md_m)
);

-- 5. 3B Kuyu Yörüngeleri: X=Easting, Y=Northing, Z=-TVDSS, M=MD
CREATE TABLE IF NOT EXISTS core.trajectories (
    trajectory_id   SERIAL PRIMARY KEY,
    wellbore_id     INTEGER NOT NULL UNIQUE REFERENCES core.wellbores(wellbore_id) ON DELETE CASCADE,
    field_id        INTEGER NOT NULL REFERENCES core.fields(field_id),
    analysis_srid   INTEGER NOT NULL,
    geom_zm         GEOMETRY(LineStringZM) NOT NULL,
    geom_2d_4326    GEOMETRY(LineString, 4326) NOT NULL,
    min_md_m        DOUBLE PRECISION NOT NULL,
    max_md_m        DOUBLE PRECISION NOT NULL,
    max_tvdss_m     DOUBLE PRECISION NOT NULL,
    max_dls_deg_30m DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    station_count   INTEGER NOT NULL CHECK (station_count >= 2),
    calculated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_traj_srid CHECK (ST_SRID(geom_zm) = analysis_srid),
    CONSTRAINT chk_traj_md   CHECK (max_md_m > min_md_m)
);

-- 6. Formasyon Tavan / Taban Derinlikleri
CREATE TABLE IF NOT EXISTS core.formation_tops (
    formation_top_id SERIAL PRIMARY KEY,
    wellbore_id      INTEGER NOT NULL REFERENCES core.wellbores(wellbore_id) ON DELETE CASCADE,
    formation_name   VARCHAR(120) NOT NULL,
    top_md_m         DOUBLE PRECISION NOT NULL CHECK (top_md_m >= 0),
    base_md_m        DOUBLE PRECISION,
    top_tvdss_m      DOUBLE PRECISION,
    base_tvdss_m     DOUBLE PRECISION,
    lithology        VARCHAR(80),
    UNIQUE (wellbore_id, formation_name, top_md_m)
);

-- 7. Sondaj NPT ve Risk Olayları (DDR'dan çıkarılıp ST_LocateAlong ile 3B yerleştirilmiş)
CREATE TABLE IF NOT EXISTS core.drilling_events (
    event_id          BIGSERIAL PRIMARY KEY,
    wellbore_id       INTEGER NOT NULL REFERENCES core.wellbores(wellbore_id) ON DELETE CASCADE,
    field_id          INTEGER NOT NULL REFERENCES core.fields(field_id),
    analysis_srid     INTEGER NOT NULL,
    report_date       DATE NOT NULL,
    md_start_m        DOUBLE PRECISION NOT NULL CHECK (md_start_m >= 0),
    md_end_m          DOUBLE PRECISION,
    tvdss_m           DOUBLE PRECISION NOT NULL,
    iadc_code         VARCHAR(16),
    event_type        VARCHAR(64) NOT NULL,
    severity          VARCHAR(16) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    npt_hours         DOUBLE PRECISION NOT NULL DEFAULT 0 CHECK (npt_hours >= 0),
    mud_weight_sg     DOUBLE PRECISION,
    formation_name    VARCHAR(120),
    extraction_method VARCHAR(32) NOT NULL DEFAULT 'RULE_TR',
    extraction_conf   DOUBLE PRECISION NOT NULL DEFAULT 1.0 CHECK (extraction_conf >= 0 AND extraction_conf <= 1),
    raw_ddr_text      TEXT NOT NULL,
    language_code     CHAR(2) NOT NULL DEFAULT 'tr',
    geom_3d           GEOMETRY(PointZM) NOT NULL,
    geom_2d_4326      GEOMETRY(Point, 4326) NOT NULL,
    is_synthetic      BOOLEAN NOT NULL DEFAULT FALSE,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_events_srid CHECK (ST_SRID(geom_3d) = analysis_srid)
);

-- 8. Planlanan Kuyular
CREATE TABLE IF NOT EXISTS core.planned_wells (
    plan_id         SERIAL PRIMARY KEY,
    field_id        INTEGER NOT NULL REFERENCES core.fields(field_id),
    plan_name       VARCHAR(120) NOT NULL,
    description     TEXT,
    rkb_elevation_m DOUBLE PRECISION NOT NULL,
    analysis_srid   INTEGER NOT NULL,
    geom_zm         GEOMETRY(LineStringZM) NOT NULL,
    geom_2d_4326    GEOMETRY(LineString, 4326) NOT NULL,
    min_md_m        DOUBLE PRECISION NOT NULL,
    max_md_m        DOUBLE PRECISION NOT NULL,
    created_by      VARCHAR(64) NOT NULL DEFAULT CURRENT_USER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_planned_srid CHECK (ST_SRID(geom_zm) = analysis_srid)
);

-- 9. Kurumsal Oracle Ana Veri Önbelleği (Python oracledb Thin Mode Senkronizasyon Hedefi)
CREATE TABLE IF NOT EXISTS federation.oracle_well_master (
    uwi                  VARCHAR(64) PRIMARY KEY,
    license_no           VARCHAR(64),
    asset_owner          VARCHAR(80),
    well_class           VARCHAR(32),    -- 'EXPLORATION', 'DEVELOPMENT', 'APPRAISAL'
    target_formation     VARCHAR(120),
    afe_budget_usd       NUMERIC(14,2),
    synced_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. ETL Veri Kalite Kapısı Red Günlüğü
CREATE TABLE IF NOT EXISTS audit.etl_rejections (
    rejection_id   BIGSERIAL PRIMARY KEY,
    pipeline_run   VARCHAR(64) NOT NULL,
    source_file    TEXT NOT NULL,
    record_key     VARCHAR(120),
    rule_name      VARCHAR(64) NOT NULL,
    reason         TEXT NOT NULL,
    raw_payload    JSONB,
    rejected_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. CRS Dönüşüm Doğrulama Kayıtları
CREATE TABLE IF NOT EXISTS audit.crs_verification_log (
    check_id         SERIAL PRIMARY KEY,
    source_srid      INTEGER NOT NULL,
    target_srid      INTEGER NOT NULL,
    control_point    VARCHAR(120) NOT NULL,
    delta_easting_m  DOUBLE PRECISION NOT NULL,
    delta_northing_m DOUBLE PRECISION NOT NULL,
    radial_diff_m    DOUBLE PRECISION NOT NULL,
    notes            TEXT,
    checked_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
