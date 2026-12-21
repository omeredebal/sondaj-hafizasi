-- ============================================================================
-- MS SQL Server 2022 Seed — Kurumsal Kule Günlük Maliyet ERP (RigOpsERP)
-- ============================================================================

IF DB_ID('RigOpsERP') IS NULL
BEGIN
    CREATE DATABASE RigOpsERP;
END
GO

USE RigOpsERP;
GO

IF OBJECT_ID('dbo.RigDailyCosts', 'U') IS NOT NULL
    DROP TABLE dbo.RigDailyCosts;
GO

CREATE TABLE dbo.RigDailyCosts (
    rig_code       VARCHAR(32) NOT NULL,
    well_uwi       VARCHAR(64) NOT NULL PRIMARY KEY,
    day_rate_usd   DECIMAL(12,2) NOT NULL,
    rig_hp         INT NOT NULL,
    rig_contractor VARCHAR(64) NOT NULL
);
GO

INSERT INTO dbo.RigDailyCosts (rig_code, well_uwi, day_rate_usd, rig_hp, rig_contractor) VALUES
('TP1500-KY1', 'TR-SYN-GBR-001', 42500.00, 1500, 'TPIC (Sentetik)'),
('TP1500-SO1', 'TR-SYN-GBR-002', 43000.00, 1500, 'TPIC (Sentetik)'),
('TP1500-NS1', 'TR-SYN-GBR-003', 42000.00, 1500, 'TPIC (Sentetik)'),
('TP1000-BTM', 'TR-SYN-BTM-001', 34000.00, 1000, 'TPIC (Sentetik)'),
('TP1000-BTM', 'TR-SYN-BTM-002', 34500.00, 1000, 'TPIC (Sentetik)'),
('TP1000-ADY', 'TR-SYN-ADY-001', 33000.00, 1000, 'TPIC (Sentetik)'),
('TP1000-ADY', 'TR-SYN-ADY-002', 33500.00, 1000, 'TPIC (Sentetik)'),
('TP1000-TRK', 'TR-SYN-TRK-001', 36000.00, 1000, 'TPIC (Sentetik)'),
('TP1500-TRK', 'TR-SYN-TRK-002', 41500.00, 1500, 'TPIC (Sentetik)'),
('TP1000-TRK', 'TR-SYN-TRK-003', 36000.00, 1000, 'TPIC (Sentetik)'),
('TP1500-TRK', 'TR-SYN-TRK-004', 41500.00, 1500, 'TPIC (Sentetik)'),
('MAERSK-INS', 'NO-15-9-F-1',    185000.00, 3000, 'Equinor Volve (Açık Veri)'),
('MAERSK-INS', 'NO-15-9-F-12',   185000.00, 3000, 'Equinor Volve (Açık Veri)');
GO
