"""TPIC / Türkiye Kara Sondajı Türkçe DDR Adaptörü.

Sentetik test veri setini (açıkça `is_synthetic=True` işaretli) okur.
Gerçek kurum verisi geldiğinde aynı arayüz (`WellDataAdapter`) ile sıfır çekirdek
değişikliği yaparak entegre olacak biçimde tasarlanmıştır.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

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


class TpicTurkishDdrAdapter(WellDataAdapter):
    """Türkiye kara sahaları ve Türkçe DDR JSON/CSV adaptörü."""

    def __init__(self, dataset_path: Path) -> None:
        self.dataset_path = dataset_path

    def load(self) -> AdapterPayload:
        if not self.dataset_path.exists():
            raise FileNotFoundError(
                f"Sentetik Türkiye veri seti bulunamadı: {self.dataset_path}. "
                "Önce `python scripts/generate_turkey_synthetic.py` çalıştırın."
            )

        data: Dict = json.loads(self.dataset_path.read_text(encoding="utf-8"))

        fields: List[FieldRecord] = [
            FieldRecord(
                field_code=f["field_code"],
                name=f["name"],
                country_code="TR",
                region_code=f["region_code"],
                analysis_srid=int(f["analysis_srid"]),
                center_lon=float(f["center_lon"]),
                center_lat=float(f["center_lat"]),
                expected_bbox=tuple(f["expected_bbox"]),  # type: ignore[arg-type]
                description=f["description"],
                is_synthetic=True,
            )
            for f in data["fields"]
        ]

        wells: List[WellRecord] = []
        for w in data["wells"]:
            wells.append(
                WellRecord(
                    field_code=w["field_code"],
                    uwi=w["uwi"],
                    well_name=w["well_name"],
                    wellbore_name=w["wellbore_name"],
                    operator_name=w["operator_name"],
                    rig_code=w["rig_code"],
                    rkb_elevation_m=float(w["rkb_elevation_m"]),
                    ground_elevation_m=float(w["ground_elevation_m"]),
                    raw_srid=int(w["raw_srid"]),
                    raw_x=float(w["raw_x"]),
                    raw_y=float(w["raw_y"]),
                    spud_date=w.get("spud_date"),
                    completion_date=w.get("completion_date"),
                    is_synthetic=True,
                    stations=[
                        SurveyStation(md_m=s["md"], inc_deg=s["inc"], azi_deg=s["azi"])
                        for s in w["stations"]
                    ],
                    formation_tops=[
                        FormationTopRecord(
                            formation_name=ft["formation_name"],
                            top_md_m=float(ft["top_md_m"]),
                            base_md_m=float(ft["base_md_m"]) if ft.get("base_md_m") is not None else None,
                            lithology=ft["lithology"],
                        )
                        for ft in w["formation_tops"]
                    ],
                    ddr_records=[
                        RawDdrRecord(
                            report_date=d["report_date"],
                            md_start_m=float(d["md_start_m"]),
                            md_end_m=float(d["md_end_m"]) if d.get("md_end_m") is not None else None,
                            iadc_code=d.get("iadc_code"),
                            npt_hours=float(d["npt_hours"]),
                            mud_weight_sg=float(d["mud_weight_sg"]) if d.get("mud_weight_sg") else None,
                            raw_text=d["raw_text"],
                            language_code="tr",
                        )
                        for d in w["ddr_records"]
                    ],
                )
            )

        planned: List[PlannedWellRecord] = [
            PlannedWellRecord(
                field_code=p["field_code"],
                plan_name=p["plan_name"],
                description=p["description"],
                rkb_elevation_m=float(p["rkb_elevation_m"]),
                raw_srid=int(p["raw_srid"]),
                raw_x=float(p["raw_x"]),
                raw_y=float(p["raw_y"]),
                stations=[
                    SurveyStation(md_m=s["md"], inc_deg=s["inc"], azi_deg=s["azi"])
                    for s in p["stations"]
                ],
            )
            for p in data["planned_wells"]
        ]

        return AdapterPayload(fields=fields, wells=wells, planned_wells=planned)
