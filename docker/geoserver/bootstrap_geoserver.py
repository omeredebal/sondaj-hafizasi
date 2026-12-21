"""GeoServer REST API Otomatik Kurulum ve Yayın Betiği.

Manuel arayüz tıklaması gerekmeden:
  1) `sondaj` workspace'ini oluşturur.
  2) PostGIS (`core` şeması) DataStore bağlantısını kurar.
  3) `wells`, `trajectories`, `drilling_events`, `planned_wells` katmanlarını ve
     parametreli `plan_risk_events` SQL View katmanını yayınlar.
  4) SLD stillerini yükler ve katmanlara atar.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import requests
from requests.auth import HTTPBasicAuth


GS_REST = os.getenv("GEOSERVER_URL", "http://geoserver:8080/geoserver/rest").rstrip("/")
GS_USER = os.getenv("GEOSERVER_USER", "admin")
GS_PASS = os.getenv("GEOSERVER_PASSWORD", "SondajGeo!2026")
PG_DB = os.getenv("POSTGRES_DB", "sondaj_db")
PG_USER = os.getenv("POSTGRES_USER", "postgres")
PG_PASS = os.getenv("POSTGRES_PASSWORD", "SondajPostgis!2026")

WORKSPACE = "sondaj"
DATASTORE = "postgis_core"
STYLES_DIR = Path(__file__).resolve().parent / "styles"


def wait_for_geoserver(auth: HTTPBasicAuth, timeout_s: int = 120) -> HTTPBasicAuth:
    candidates = [auth]
    if auth.password != "geoserver":
        candidates.append(HTTPBasicAuth(auth.username, "geoserver"))

    deadline = time.time() + timeout_s
    while time.time() < deadline:
        for cand in candidates:
            try:
                r = requests.get(f"{GS_REST}/about/version.json", auth=cand, timeout=5)
                if r.status_code == 200:
                    print(f"[GeoServer] Hazır (kullanıcı: {cand.username}).")
                    return cand
            except requests.RequestException:
                pass
        time.sleep(3)
    raise RuntimeError("GeoServer REST API zaman aşımına uğradı.")


def ensure_workspace(auth: HTTPBasicAuth) -> None:
    r = requests.get(f"{GS_REST}/workspaces/{WORKSPACE}.json", auth=auth)
    if r.status_code == 200:
        print(f"[GeoServer] Workspace zaten mevcut: {WORKSPACE}")
        return
    resp = requests.post(
        f"{GS_REST}/workspaces",
        auth=auth,
        json={"workspace": {"name": WORKSPACE}},
        headers={"Content-Type": "application/json"},
    )
    resp.raise_for_status()
    print(f"[GeoServer] Workspace oluşturuldu: {WORKSPACE}")


def ensure_postgis_datastore(auth: HTTPBasicAuth) -> None:
    url = f"{GS_REST}/workspaces/{WORKSPACE}/datastores/{DATASTORE}.json"
    if requests.get(url, auth=auth).status_code == 200:
        print(f"[GeoServer] DataStore zaten mevcut: {DATASTORE}")
        return

    payload = {
        "dataStore": {
            "name": DATASTORE,
            "connectionParameters": {
                "entry": [
                    {"@key": "host", "$": "postgis"},
                    {"@key": "port", "$": "5432"},
                    {"@key": "database", "$": PG_DB},
                    {"@key": "schema", "$": "core"},
                    {"@key": "user", "$": PG_USER},
                    {"@key": "passwd", "$": PG_PASS},
                    {"@key": "dbtype", "$": "postgis"},
                    {"@key": "Expose primary keys", "$": "true"},
                ]
            },
        }
    }
    resp = requests.post(
        f"{GS_REST}/workspaces/{WORKSPACE}/datastores",
        auth=auth,
        json=payload,
        headers={"Content-Type": "application/json"},
    )
    resp.raise_for_status()
    print(f"[GeoServer] PostGIS DataStore oluşturuldu: {DATASTORE}")


def upload_style(auth: HTTPBasicAuth, style_name: str, sld_file: Path) -> None:
    sld_xml = sld_file.read_bytes()
    check = requests.get(f"{GS_REST}/workspaces/{WORKSPACE}/styles/{style_name}.json", auth=auth)
    if check.status_code != 200:
        r = requests.post(
            f"{GS_REST}/workspaces/{WORKSPACE}/styles",
            auth=auth,
            json={"style": {"name": style_name, "filename": f"{style_name}.sld"}},
            headers={"Content-Type": "application/json"},
        )
        r.raise_for_status()

    put_r = requests.put(
        f"{GS_REST}/workspaces/{WORKSPACE}/styles/{style_name}",
        auth=auth,
        data=sld_xml,
        headers={"Content-Type": "application/vnd.ogc.sld+xml"},
    )
    put_r.raise_for_status()
    print(f"[GeoServer] Stil yüklendi: {WORKSPACE}:{style_name}")


def publish_table_layer(
    auth: HTTPBasicAuth,
    layer_name: str,
    native_table: str,
    title: str,
    default_style: str,
) -> None:
    check = requests.get(
        f"{GS_REST}/workspaces/{WORKSPACE}/datastores/{DATASTORE}/featuretypes/{layer_name}.json",
        auth=auth,
    )
    if check.status_code != 200:
        payload = {
            "featureType": {
                "name": layer_name,
                "nativeName": native_table,
                "title": title,
                "srs": "EPSG:4326",
                "enabled": True,
            }
        }
        r = requests.post(
            f"{GS_REST}/workspaces/{WORKSPACE}/datastores/{DATASTORE}/featuretypes",
            auth=auth,
            json=payload,
            headers={"Content-Type": "application/json"},
        )
        r.raise_for_status()
        print(f"[GeoServer] Katman yayınlandı: {WORKSPACE}:{layer_name}")

    # Varsayılan stil ataması
    style_resp = requests.put(
        f"{GS_REST}/layers/{WORKSPACE}:{layer_name}",
        auth=auth,
        json={"layer": {"defaultStyle": {"name": f"{WORKSPACE}:{default_style}"}}},
        headers={"Content-Type": "application/json"},
    )
    style_resp.raise_for_status()


def publish_risk_sqlview(auth: HTTPBasicAuth) -> None:
    """Parametreli PostGIS SQL View (plan_id, h_rad, v_win) yayınlar."""
    layer_name = "plan_risk_events"
    check = requests.get(
        f"{GS_REST}/workspaces/{WORKSPACE}/datastores/{DATASTORE}/featuretypes/{layer_name}.json",
        auth=auth,
    )
    if check.status_code == 200:
        print(f"[GeoServer] SQL View zaten mevcut: {WORKSPACE}:{layer_name}")
        return

    sql_query = (
        "SELECT event_id, well_name, event_type, severity, npt_hours, formation_name, "
        "horizontal_dist_m, vertical_diff_m, "
        "ST_SetSRID(ST_MakePoint(lon, lat), 4326) AS geom "
        "FROM core.get_planned_well_risk_events(%plan_id%, %h_rad%, %v_win%, 25)"
    )
    payload = {
        "featureType": {
            "name": layer_name,
            "nativeName": layer_name,
            "title": "Planlanan Kuyu Komşu Risk Olayları (Parametreli SQL View)",
            "srs": "EPSG:4326",
            "enabled": True,
            "metadata": {
                "entry": [
                    {
                        "@key": "JDBC_VIRTUAL_TABLE",
                        "virtualTable": {
                            "name": layer_name,
                            "sql": sql_query,
                            "escapeSql": False,
                            "keyColumn": "event_id",
                            "geometry": {"name": "geom", "type": "Point", "srid": 4326},
                            "parameter": [
                                {"name": "plan_id", "defaultValue": "1", "regexpValidator": "^[0-9]+$"},
                                {"name": "h_rad", "defaultValue": "1500", "regexpValidator": "^[0-9.]+$"},
                                {"name": "v_win", "defaultValue": "75", "regexpValidator": "^[0-9.]+$"},
                            ],
                        },
                    }
                ]
            },
        }
    }
    r = requests.post(
        f"{GS_REST}/workspaces/{WORKSPACE}/datastores/{DATASTORE}/featuretypes",
        auth=auth,
        json=payload,
        headers={"Content-Type": "application/json"},
    )
    r.raise_for_status()
    requests.put(
        f"{GS_REST}/layers/{WORKSPACE}:{layer_name}",
        auth=auth,
        json={"layer": {"defaultStyle": {"name": f"{WORKSPACE}:npt_events"}}},
        headers={"Content-Type": "application/json"},
    ).raise_for_status()
    print(f"[GeoServer] Parametreli SQL View yayınlandı: {WORKSPACE}:{layer_name}")


def main() -> None:
    auth = wait_for_geoserver(HTTPBasicAuth(GS_USER, GS_PASS))
    ensure_workspace(auth)
    ensure_postgis_datastore(auth)

    for sname in ("wells", "trajectories", "npt_events", "npt_heatmap"):
        upload_style(auth, sname, STYLES_DIR / f"{sname}.sld")

    publish_table_layer(auth, "wells", "v_gs_wells", "Sondaj Kuyuları", "wells")
    publish_table_layer(auth, "trajectories", "v_gs_trajectories", "Kuyu Yörüngeleri (2B İzdüşüm)", "trajectories")
    publish_table_layer(auth, "drilling_events", "v_gs_drilling_events", "Sondaj NPT Olayları", "npt_events")
    publish_table_layer(auth, "planned_wells", "v_gs_planned_wells", "Planlanan Kuyular", "trajectories")
    publish_risk_sqlview(auth)
    print("[GeoServer] Tüm katman ve stiller başarıyla yayınlandı.")


if __name__ == "__main__":
    main()
