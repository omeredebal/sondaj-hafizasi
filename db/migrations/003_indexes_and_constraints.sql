-- ============================================================================
-- 003: Mekânsal (3B N-Boyutlu + 2B) ve Analitik İndeksler
-- ============================================================================

-- N-Boyutlu (3B/4B) GiST İndeksler: ST_3DDWithin ve &&& operatörünü hızlandırır
CREATE INDEX IF NOT EXISTS idx_trajectories_geom_zm_nd
    ON core.trajectories USING GIST (geom_zm gist_geometry_ops_nd);

CREATE INDEX IF NOT EXISTS idx_drilling_events_geom_3d_nd
    ON core.drilling_events USING GIST (geom_3d gist_geometry_ops_nd);

CREATE INDEX IF NOT EXISTS idx_planned_wells_geom_zm_nd
    ON core.planned_wells USING GIST (geom_zm gist_geometry_ops_nd);

-- GeoServer WMS / WFS / MVT yayınları için 2B GiST indeksler
CREATE INDEX IF NOT EXISTS idx_wells_surface_4326
    ON core.wells USING GIST (surface_geom_4326);

CREATE INDEX IF NOT EXISTS idx_trajectories_2d_4326
    ON core.trajectories USING GIST (geom_2d_4326);

CREATE INDEX IF NOT EXISTS idx_drilling_events_2d_4326
    ON core.drilling_events USING GIST (geom_2d_4326);

CREATE INDEX IF NOT EXISTS idx_planned_wells_2d_4326
    ON core.planned_wells USING GIST (geom_2d_4326);

-- Analitik B-Tree indeksler
CREATE INDEX IF NOT EXISTS idx_wells_field
    ON core.wells (field_id);

CREATE INDEX IF NOT EXISTS idx_wellbores_well
    ON core.wellbores (well_id);

CREATE INDEX IF NOT EXISTS idx_drilling_events_field_type_sev
    ON core.drilling_events (field_id, event_type, severity);

CREATE INDEX IF NOT EXISTS idx_drilling_events_formation
    ON core.drilling_events (field_id, formation_name);

CREATE INDEX IF NOT EXISTS idx_drilling_events_wellbore_md
    ON core.drilling_events (wellbore_id, md_start_m);

CREATE INDEX IF NOT EXISTS idx_formation_tops_wellbore_md
    ON core.formation_tops (wellbore_id, top_md_m);
