"""ETL Veri Kalite Kapıları (Data Quality Gates).

Kirli sondaj verisi (ters MD, aşırı DLS, kapsam dışı derinlik, X/Y yer değişmiş
koordinatlar) veritabanına sessizce yazılmaz; gerekçesiyle yakalanıp reddedilir.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

from etl.src.geo.minimum_curvature import ComputedStation, SurveyStation


@dataclass(frozen=True)
class QualityIssue:
    rule_name: str
    severity: str  # 'REJECT' | 'WARN'
    reason: str


def validate_survey_stations(stations: List[SurveyStation]) -> List[QualityIssue]:
    issues: List[QualityIssue] = []
    if len(stations) < 2:
        issues.append(QualityIssue("MIN_STATIONS", "REJECT", "En az 2 sapma istasyonu gereklidir."))
        return issues

    prev_md: Optional[float] = None
    for st in stations:
        if st.md_m < 0:
            issues.append(QualityIssue("NEGATIVE_MD", "REJECT", f"Negatif MD geçersiz: {st.md_m}"))
        if not (0.0 <= st.inc_deg <= 180.0):
            issues.append(QualityIssue("INVALID_INC", "REJECT", f"Eğim 0-180 dışı: {st.inc_deg}"))
        if not (0.0 <= st.azi_deg <= 360.0):
            issues.append(QualityIssue("INVALID_AZI", "REJECT", f"Azimut 0-360 dışı: {st.azi_deg}"))
        if prev_md is not None and st.md_m <= prev_md:
            issues.append(
                QualityIssue(
                    "NON_MONOTONIC_MD",
                    "REJECT",
                    f"MD monoton artmıyor: {prev_md} -> {st.md_m}",
                )
            )
        prev_md = st.md_m
    return issues


def validate_computed_trajectory(
    computed: List[ComputedStation],
    max_allowed_dls: float = 18.0,
) -> List[QualityIssue]:
    issues: List[QualityIssue] = []
    max_dls = max((s.dls_deg_30m for s in computed), default=0.0)
    if max_dls > max_allowed_dls:
        issues.append(
            QualityIssue(
                "EXCESSIVE_DLS",
                "WARN",
                f"Fiziksel olarak yüksek köpek bacağı şiddeti (DLS): {max_dls:.2f}°/30m",
            )
        )
    return issues


def validate_event_depth(md_m: float, min_md_m: float, max_md_m: float) -> Optional[QualityIssue]:
    if md_m < min_md_m or md_m > max_md_m:
        return QualityIssue(
            "EVENT_MD_OUT_OF_RANGE",
            "REJECT",
            f"Olay MD ({md_m} m) kuyu yörünge aralığı [{min_md_m}, {max_md_m}] dışında.",
        )
    return None


def validate_geographic_bounds(
    lon: float,
    lat: float,
    expected_bbox: Tuple[float, float, float, float],
) -> Optional[QualityIssue]:
    """Dönüşüm sonrası X/Y yer değişimi veya hatalı SRID durumlarını yakalar."""
    min_lon, min_lat, max_lon, max_lat = expected_bbox
    if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
        return QualityIssue(
            "CRS_OUT_OF_BOUNDS",
            "REJECT",
            f"Dönüştürülen nokta ({lon:.4f}, {lat:.4f}) beklenen saha kutusu {expected_bbox} dışında. "
            "X/Y ekseni ters veya kaynak SRID hatalı olabilir.",
        )
    return None
