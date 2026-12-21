-- ============================================================================
-- 007: Faz 3 (Opsiyonel) — Bölümlenmiş Zaman Serisi Telemetri & Canlı Uyarılar
-- ============================================================================

CREATE TABLE IF NOT EXISTS telemetry.rig_realtime_logs (
    log_id         BIGSERIAL,
    rig_code       VARCHAR(32) NOT NULL,
    wellbore_id    INTEGER NOT NULL,
    measured_at    TIMESTAMPTZ NOT NULL,
    bit_md_m       DOUBLE PRECISION NOT NULL,
    rop_m_hr       DOUBLE PRECISION,
    wob_klbf       DOUBLE PRECISION,
    hookload_klbf  DOUBLE PRECISION,
    spp_bar        DOUBLE PRECISION,
    mud_flow_lpm   DOUBLE PRECISION,
    PRIMARY KEY (log_id, measured_at)
) PARTITION BY RANGE (measured_at);

CREATE TABLE IF NOT EXISTS telemetry.rig_realtime_logs_2026_12
    PARTITION OF telemetry.rig_realtime_logs
    FOR VALUES FROM ('2026-12-01 00:00:00+00') TO ('2027-01-01 00:00:00+00');

CREATE TABLE IF NOT EXISTS telemetry.rig_realtime_logs_default
    PARTITION OF telemetry.rig_realtime_logs DEFAULT;

-- Zaman serisi için küçük yer kaplayan BRIN indeksi
CREATE INDEX IF NOT EXISTS idx_realtime_measured_at_brin
    ON telemetry.rig_realtime_logs USING BRIN (measured_at);

CREATE TABLE IF NOT EXISTS telemetry.drilling_alerts (
    alert_id          BIGSERIAL PRIMARY KEY,
    rig_code          VARCHAR(32) NOT NULL,
    wellbore_id       INTEGER NOT NULL,
    bit_md_m          DOUBLE PRECISION NOT NULL,
    matched_event_id  BIGINT REFERENCES core.drilling_events(event_id) ON DELETE SET NULL,
    event_type        VARCHAR(64) NOT NULL,
    severity          VARCHAR(16) NOT NULL,
    horizontal_dist_m DOUBLE PRECISION NOT NULL,
    vertical_diff_m   DOUBLE PRECISION NOT NULL,
    message           TEXT NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
