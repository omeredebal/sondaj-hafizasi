-- ============================================================================
-- 001: PostGIS Eklentileri ve Şema Mimarisi
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS federation;
CREATE SCHEMA IF NOT EXISTS telemetry;
CREATE SCHEMA IF NOT EXISTS audit;

COMMENT ON SCHEMA core IS 'Çekirdek 3B kuyu yörüngeleri, formasyonlar ve DDR NPT olayları';
COMMENT ON SCHEMA federation IS 'Oracle ve MS SQL Server kurumsal veri federasyon katmanı';
COMMENT ON SCHEMA telemetry IS 'Faz 3 canlı kule sensör akışı ve uyarı kayıtları';
COMMENT ON SCHEMA audit IS 'ETL veri kalite kapıları ve CRS doğrulama kayıtları';
