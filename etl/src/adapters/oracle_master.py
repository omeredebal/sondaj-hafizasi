"""Oracle Free 23ai Kurumsal Kuyu Ana Verisi Senkronizasyon Adaptörü.

`oracledb` paketinin saf-Python Thin Mode özelliğini kullanır;
Oracle Instant Client olmadan hem x86_64 hem Apple Silicon (arm64) üzerinde çalışır.
"""

from __future__ import annotations

import logging
import psycopg

from etl.src.config import settings

logger = logging.getLogger(__name__)


def sync_oracle_well_master() -> int:
    """Oracle `WELL_MASTER` tablosunu PostgreSQL `federation.oracle_well_master`'a senkronize eder."""
    try:
        import oracledb
    except ImportError:
        logger.warning("oracledb paketi kurulu değil, Oracle senkronizasyonu atlandı.")
        return 0

    try:
        ora_conn = oracledb.connect(
            user=settings.oracle_user,
            password=settings.oracle_password,
            dsn=settings.oracle_dsn,
        )
    except Exception as exc:
        logger.info("Oracle profili aktif değil veya erişilemedi (%s); senkronizasyon atlandı.", exc)
        return 0

    synced = 0
    with ora_conn, ora_conn.cursor() as o_cur:
        o_cur.execute(
            """
            SELECT UWI, LICENSE_NO, ASSET_OWNER, WELL_CLASS, TARGET_FORMATION, AFE_BUDGET_USD
            FROM WELL_MASTER
            """
        )
        rows = o_cur.fetchall()

    with psycopg.connect(settings.pg_dsn) as pg_conn:
        with pg_conn.cursor() as p_cur:
            for row in rows:
                p_cur.execute(
                    """
                    INSERT INTO federation.oracle_well_master
                        (uwi, license_no, asset_owner, well_class, target_formation, afe_budget_usd, synced_at)
                    VALUES (%s, %s, %s, %s, %s, %s, NOW())
                    ON CONFLICT (uwi) DO UPDATE SET
                        license_no = EXCLUDED.license_no,
                        asset_owner = EXCLUDED.asset_owner,
                        well_class = EXCLUDED.well_class,
                        target_formation = EXCLUDED.target_formation,
                        afe_budget_usd = EXCLUDED.afe_budget_usd,
                        synced_at = NOW()
                    """,
                    row,
                )
                synced += 1
        pg_conn.commit()

    logger.info("Oracle WELL_MASTER senkronizasyonu tamamlandı: %d kayıt.", synced)
    return synced
