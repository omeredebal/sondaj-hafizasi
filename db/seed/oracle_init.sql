-- ============================================================================
-- Oracle Free 23ai Seed — Kurumsal Kuyu Ana Verisi (WELL_MASTER)
-- ============================================================================

ALTER SESSION SET CONTAINER = FREEPDB1;

CREATE TABLE sondaj_ora.WELL_MASTER (
    UWI              VARCHAR2(64) PRIMARY KEY,
    LICENSE_NO       VARCHAR2(64),
    ASSET_OWNER      VARCHAR2(80),
    WELL_CLASS       VARCHAR2(32),
    TARGET_FORMATION VARCHAR2(120),
    AFE_BUDGET_USD   NUMBER(14,2)
);

INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-GBR-001', 'SYN-AR-M48-01', 'TPAO / TPIC (Sentetik)', 'DEVELOPMENT', 'Mardin Grubu', 6800000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-GBR-002', 'SYN-AR-M48-01', 'TPAO / TPIC (Sentetik)', 'DEVELOPMENT', 'Mardin Grubu', 7100000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-GBR-003', 'SYN-AR-M48-02', 'TPAO / TPIC (Sentetik)', 'APPRAISAL',   'Karaboğaz / Mardin', 7450000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-BTM-001', 'SYN-AR-M47-11', 'TPAO / TPIC (Sentetik)', 'DEVELOPMENT', 'Garzan Kireçtaşı', 4900000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-BTM-002', 'SYN-AR-M47-11', 'TPAO / TPIC (Sentetik)', 'DEVELOPMENT', 'Garzan / Mardin', 5100000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-ADY-001', 'SYN-AR-M41-04', 'TPAO / TPIC (Sentetik)', 'DEVELOPMENT', 'Karaboğa / Mardin', 4600000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-ADY-002', 'SYN-AR-M41-04', 'TPAO / TPIC (Sentetik)', 'EXPLORATION', 'Derdere', 5200000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-TRK-001', 'SYN-AR-F19-08', 'TPAO / TPIC (Sentetik)', 'DEVELOPMENT', 'Hamitabat Doğal Gaz', 5800000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-TRK-002', 'SYN-AR-F19-08', 'TPAO / TPIC (Sentetik)', 'DEVELOPMENT', 'Mezardere / Hamitabat', 6100000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-TRK-003', 'SYN-AR-F19-09', 'TPAO / TPIC (Sentetik)', 'APPRAISAL',   'Hamitabat Doğal Gaz', 6350000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('TR-SYN-TRK-004', 'SYN-AR-F19-09', 'TPAO / TPIC (Sentetik)', 'DEVELOPMENT', 'Osmancık / Hamitabat', 5950000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('NO-15-9-F-1',    'PL046-VOLVE',   'Equinor (Açık Veri)',    'EXPLORATION', 'Hugin Formation', 32000000);
INSERT INTO sondaj_ora.WELL_MASTER VALUES ('NO-15-9-F-12',   'PL046-VOLVE',   'Equinor (Açık Veri)',    'DEVELOPMENT', 'Hugin Formation', 29500000);
COMMIT;
