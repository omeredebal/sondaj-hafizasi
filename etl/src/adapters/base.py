"""Tüm veri kaynakları için ortak adaptör arayüzü ve veri sözleşmeleri."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from etl.src.geo.minimum_curvature import SurveyStation


@dataclass
class FieldRecord:
    field_code: str
    name: str
    country_code: str
    region_code: str
    analysis_srid: int
    center_lon: float
    center_lat: float
    expected_bbox: Tuple[float, float, float, float]  # (min_lon, min_lat, max_lon, max_lat)
    description: str
    is_synthetic: bool


@dataclass
class FormationTopRecord:
    formation_name: str
    top_md_m: float
    base_md_m: Optional[float]
    lithology: str


@dataclass
class RawDdrRecord:
    report_date: str
    md_start_m: float
    md_end_m: Optional[float]
    iadc_code: Optional[str]
    npt_hours: float
    mud_weight_sg: Optional[float]
    raw_text: str
    language_code: str


@dataclass
class WellRecord:
    field_code: str
    uwi: str
    well_name: str
    wellbore_name: str
    operator_name: str
    rig_code: str
    rkb_elevation_m: float
    ground_elevation_m: Optional[float]
    raw_srid: int
    raw_x: float
    raw_y: float
    spud_date: Optional[str]
    completion_date: Optional[str]
    is_synthetic: bool
    stations: List[SurveyStation] = field(default_factory=list)
    formation_tops: List[FormationTopRecord] = field(default_factory=list)
    ddr_records: List[RawDdrRecord] = field(default_factory=list)


@dataclass
class PlannedWellRecord:
    field_code: str
    plan_name: str
    description: str
    rkb_elevation_m: float
    raw_srid: int
    raw_x: float
    raw_y: float
    stations: List[SurveyStation] = field(default_factory=list)


@dataclass
class AdapterPayload:
    fields: List[FieldRecord] = field(default_factory=list)
    wells: List[WellRecord] = field(default_factory=list)
    planned_wells: List[PlannedWellRecord] = field(default_factory=list)


class WellDataAdapter(ABC):
    """Yeni bir kurum/format (örn. gerçek TPIC DDR şablonu) bu sınıftan türetilir."""

    @abstractmethod
    def load(self) -> AdapterPayload:
        raise NotImplementedError
