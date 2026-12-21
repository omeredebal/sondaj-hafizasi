"""MS SQL Server / Azure SQL Edge Seed Betiği (Saf Python — python-tds).

ODBC sürücüsü veya sqlcmd gerektirmeden db/seed/mssql_init.sql içindeki GO
bloklarını çalıştırarak RigOpsERP.dbo.RigDailyCosts tablosunu oluşturur.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytds


def seed_mssql() -> None:
    host = os.getenv("MSSQL_HOST", "localhost")
    port = int(os.getenv("MSSQL_PORT", "1433"))
    password = os.getenv("MSSQL_SA_PASSWORD", "MssqlStrong!Pass2026")
    sql_path = Path(__file__).resolve().parents[1] / "db" / "seed" / "mssql_init.sql"
    raw_sql = sql_path.read_text(encoding="utf-8")

    batches = [b.strip() for b in re.split(r"(?im)^\s*GO\s*$", raw_sql) if b.strip()]

    with pytds.connect(
        server=host,
        port=port,
        database="master",
        user="sa",
        password=password,
        autocommit=True,
    ) as conn:
        with conn.cursor() as cur:
            for batch in batches:
                cur.execute(batch)

            cur.execute("SELECT COUNT(*) FROM RigOpsERP.dbo.RigDailyCosts;")
            row = cur.fetchone()
            count = row[0] if row else 0
            print(f"[MSSQL Seed] RigOpsERP.dbo.RigDailyCosts hazır: {count} kule maliyet kaydı.")


if __name__ == "__main__":
    seed_mssql()
