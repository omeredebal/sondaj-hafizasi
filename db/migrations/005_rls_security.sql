-- ============================================================================
-- 005: Satır Bazlı Güvenlik (Row-Level Security — RLS)
-- Senaryo: Bölge müdürlükleri yalnızca kendi sahalarını, Merkez tüm sahaları görür.
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'role_merkez_muhendis') THEN
        CREATE ROLE role_merkez_muhendis NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'role_batman_bolge') THEN
        CREATE ROLE role_batman_bolge NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'role_adiyaman_bolge') THEN
        CREATE ROLE role_adiyaman_bolge NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'role_trakya_bolge') THEN
        CREATE ROLE role_trakya_bolge NOLOGIN;
    END IF;
END $$;

GRANT USAGE ON SCHEMA core TO role_merkez_muhendis, role_batman_bolge, role_adiyaman_bolge, role_trakya_bolge;
GRANT SELECT ON ALL TABLES IN SCHEMA core TO role_merkez_muhendis, role_batman_bolge, role_adiyaman_bolge, role_trakya_bolge;

ALTER TABLE core.drilling_events ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS rls_events_merkez   ON core.drilling_events;
DROP POLICY IF EXISTS rls_events_batman   ON core.drilling_events;
DROP POLICY IF EXISTS rls_events_adiyaman ON core.drilling_events;
DROP POLICY IF EXISTS rls_events_trakya   ON core.drilling_events;

CREATE POLICY rls_events_merkez ON core.drilling_events
    FOR SELECT TO role_merkez_muhendis
    USING (TRUE);

CREATE POLICY rls_events_batman ON core.drilling_events
    FOR SELECT TO role_batman_bolge
    USING (
        EXISTS (
            SELECT 1 FROM core.fields f
            WHERE f.field_id = drilling_events.field_id
              AND f.region_code IN ('BATMAN', 'SIRNAK')
        )
    );

CREATE POLICY rls_events_adiyaman ON core.drilling_events
    FOR SELECT TO role_adiyaman_bolge
    USING (
        EXISTS (
            SELECT 1 FROM core.fields f
            WHERE f.field_id = drilling_events.field_id
              AND f.region_code = 'ADIYAMAN'
        )
    );

CREATE POLICY rls_events_trakya ON core.drilling_events
    FOR SELECT TO role_trakya_bolge
    USING (
        EXISTS (
            SELECT 1 FROM core.fields f
            WHERE f.field_id = drilling_events.field_id
              AND f.region_code = 'TRAKYA'
        )
    );

-- Mülakat demo testi:
--   SET ROLE role_batman_bolge;
--   SELECT f.region_code, COUNT(*) FROM core.drilling_events e JOIN core.fields f USING(field_id) GROUP BY 1;
--   RESET ROLE;
