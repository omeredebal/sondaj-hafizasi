import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    pg_dsn: str = os.getenv(
        "PG_DSN",
        "postgresql://postgres:SondajPostgis!2026@localhost:5432/sondaj_db",
    )
    geoserver_url: str = os.getenv("GEOSERVER_URL", "http://localhost:8080/geoserver/rest")
    geoserver_user: str = os.getenv("GEOSERVER_USER", "admin")
    geoserver_password: str = os.getenv("GEOSERVER_PASSWORD", "SondajGeo!2026")
    oracle_dsn: str = os.getenv("ORACLE_DSN", "oracle:1521/FREEPDB1")
    oracle_user: str = os.getenv("ORACLE_USER", "sondaj_ora")
    oracle_password: str = os.getenv("ORACLE_PASSWORD", "SondajOra!2026")
    rabbitmq_url: str = os.getenv(
        "RABBITMQ_URL",
        "amqp://sondaj_mq:RabbitMq!2026@localhost:5672/",
    )
    data_dir: Path = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parents[2] / "data"))


settings = Settings()
