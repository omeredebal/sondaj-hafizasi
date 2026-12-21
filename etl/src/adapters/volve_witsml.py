"""Equinor Volve WITSML XML (v1.3.1 / v1.4.1) ve DDR Adaptörü.

Gerçek Equinor Volve veri seti `data/raw/volve/` altına konulursa onu okur;
konulmadıysa repoyla birlikte gelen `data/sample/` WITSML 1.4.1 örneklerini kullanır.
"""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from etl.src.adapters.base import (
    AdapterPayload,
    FieldRecord,
    FormationTopRecord,
    PlannedWellRecord,
    RawDdrRecord,
    WellDataAdapter,
    WellRecord,
)
from etl.src.geo.minimum_curvature import SurveyStation


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _find_child_float(elem: ET.Element, child_name: str) -> Optional[float]:
    for ch in elem:
        if _strip_ns(ch.tag) == child_name and ch.text:
            val = float(ch.text.strip())
            uom = (ch.attrib.get("uom") or "").lower()
            # WITSML açıları radyan (rad) veya derece (dega/deg) olabilir
            if uom == "rad":
                val = math.degrees(val)
            elif uom == "ft":
                val = val * 0.3048
            return val
    return None


def parse_witsml_trajectory_xml(
    xml_path: Path,
) -> Tuple[List[SurveyStation], List[Tuple[float, float, float]]]:
    """WITSML XML dosyasından sapma istasyonlarını ve (varsa) referans N/E/TVD değerlerini okur."""
    tree = ET.parse(xml_path)
    root = tree.getroot()

    stations: List[SurveyStation] = []
    ref_netvd: List[Tuple[float, float, float]] = []

    for elem in root.iter():
        if _strip_ns(elem.tag) != "trajectoryStation":
            continue
        md = _find_child_float(elem, "md")
        inc = _find_child_float(elem, "incl")
        azi = _find_child_float(elem, "azi")
        if md is None or inc is None or azi is None:
            continue

        stations.append(SurveyStation(md_m=md, inc_deg=inc, azi_deg=azi))

        disp_ns = _find_child_float(elem, "dispNs")
        disp_ew = _find_child_float(elem, "dispEw")
        tvd = _find_child_float(elem, "tvd")
        if disp_ns is not None and disp_ew is not None and tvd is not None:
            ref_netvd.append((disp_ns, disp_ew, tvd))

    return stations, ref_netvd


class VolveWitsmlAdapter(WellDataAdapter):
    """Equinor Volve Field (Kuzey Denizi, Blok 15/9) açık veri seti adaptörü."""

    def __init__(self, sample_dir: Path) -> None:
        self.sample_dir = sample_dir

    def load(self) -> AdapterPayload:
        volve_field = FieldRecord(
            field_code="VOLVE-15-9",
            name="Volve Field (Kuzey Denizi — Equinor Açık Veri)",
            country_code="NO",
            region_code="VOLVE",
            analysis_srid=25831,  # ETRS89 / UTM Zone 31N
            center_lon=1.89,
            center_lat=58.44,
            expected_bbox=(1.2, 58.0, 2.5, 59.0),
            description="Equinor açık Volve WITSML 1.4.1 referans doğrulama veri seti (Kaynak: ED50 UTM 31N / EPSG:23031).",
            is_synthetic=False,
        )

        ddr_path = self.sample_dir / "volve_sample_ddr.json"
        if not ddr_path.exists():
            return AdapterPayload(fields=[volve_field])

        meta: Dict = json.loads(ddr_path.read_text(encoding="utf-8"))
        wells: List[WellRecord] = []

        for w in meta.get("wells", []):
            xml_file = self.sample_dir / w["witsml_file"]
            stations, _ = parse_witsml_trajectory_xml(xml_file)

            formations = [
                FormationTopRecord(
                    formation_name=ft["formation_name"],
                    top_md_m=float(ft["top_md_m"]),
                    base_md_m=float(ft["base_md_m"]) if ft.get("base_md_m") is not None else None,
                    lithology=ft.get("lithology", "Sandstone"),
                )
                for ft in w.get("formation_tops", [])
            ]

            ddrs = [
                RawDdrRecord(
                    report_date=d["report_date"],
                    md_start_m=float(d["md_start_m"]),
                    md_end_m=float(d["md_end_m"]) if d.get("md_end_m") is not None else None,
                    iadc_code=d.get("iadc_code"),
                    npt_hours=float(d["npt_hours"]),
                    mud_weight_sg=float(d["mud_weight_sg"]) if d.get("mud_weight_sg") else None,
                    raw_text=d["raw_text"],
                    language_code="en",
                )
                for d in w.get("ddr_records", [])
            ]

            wells.append(
                WellRecord(
                    field_code=volve_field.field_code,
                    uwi=w["uwi"],
                    well_name=w["well_name"],
                    wellbore_name=w["wellbore_name"],
                    operator_name="Equinor",
                    rig_code=w.get("rig_code", "MAERSK-INS"),
                    rkb_elevation_m=float(w["rkb_elevation_m"]),
                    ground_elevation_m=float(w.get("water_depth_m", -91.0)),
                    raw_srid=23031,  # ED50 / UTM 31N
                    raw_x=float(w["raw_x"]),
                    raw_y=float(w["raw_y"]),
                    spud_date=w.get("spud_date"),
                    completion_date=w.get("completion_date"),
                    is_synthetic=False,
                    stations=stations,
                    formation_tops=formations,
                    ddr_records=ddrs,
                )
            )

        planned: List[PlannedWellRecord] = []
        for p in meta.get("planned_wells", []):
            planned.append(
                PlannedWellRecord(
                    field_code=volve_field.field_code,
                    plan_name=p["plan_name"],
                    description=p["description"],
                    rkb_elevation_m=float(p["rkb_elevation_m"]),
                    raw_srid=23031,
                    raw_x=float(p["raw_x"]),
                    raw_y=float(p["raw_y"]),
                    stations=[
                        SurveyStation(md_m=s["md"], inc_deg=s["inc"], azi_deg=s["azi"])
                        for s in p["stations"]
                    ],
                )
            )

        return AdapterPayload(fields=[volve_field], wells=wells, planned_wells=planned)
