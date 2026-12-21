"""Faz 3 (Opsiyonel) — Canlı Kule Sensör Verisi Yeniden Oynatıcısı (RabbitMQ Producer).

Kullanım (`--profile realtime` aktifken):
    make replay
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone

import pika
import psycopg

from etl.src.config import settings


def replay_live_drilling(step_m: float = 40.0, delay_sec: float = 0.6) -> None:
    with psycopg.connect(settings.pg_dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT wb.wellbore_id, w.well_name, COALESCE(w.rig_code, 'TP1500-KY1'), t.min_md_m, t.max_md_m
                FROM core.trajectories t
                JOIN core.wellbores wb USING (wellbore_id)
                JOIN core.wells w USING (well_id)
                ORDER BY wb.wellbore_id ASC
                LIMIT 1
                """
            )
            row = cur.fetchone()
            if not row:
                raise RuntimeError("Oynatılacak kuyu yörüngesi bulunamadı. Önce `make etl` çalıştırın.")
            wellbore_id, well_name, rig_code, min_md, max_md = row

    params = pika.URLParameters(settings.rabbitmq_url)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.exchange_declare(exchange="drilling.topic", exchange_type="topic", durable=True)

    routing_key = f"rig.{rig_code}.realtime"
    print(f"[Replayer] Kuyu: {well_name} (wellbore_id={wellbore_id}) -> {routing_key}")

    md = max(min_md + 500.0, 1000.0)
    while md <= max_md:
        payload = {
            "rigCode": rig_code,
            "wellboreId": wellbore_id,
            "wellName": well_name,
            "measuredAt": datetime.now(timezone.utc).isoformat(),
            "bitMdM": round(md, 1),
            "ropMHr": 14.2,
            "wobKlbf": 22.5,
            "sppBar": 168.0,
        }
        channel.basic_publish(
            exchange="drilling.topic",
            routing_key=routing_key,
            body=json.dumps(payload).encode("utf-8"),
            properties=pika.BasicProperties(content_type="application/json", delivery_mode=2),
        )
        print(f"  -> Gönderildi: bit_md={md:.1f} m")
        md += step_m
        time.sleep(delay_sec)

    connection.close()
    print("[Replayer] Canlı oynatma tamamlandı.")


if __name__ == "__main__":
    replay_live_drilling()
