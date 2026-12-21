"""Koordinat Referans Sistemi (CRS) ve TUREF 3° TM dilim yönetim modülü.

Türkiye 26°D – 45°D arasında 7 adet 3° TM diliminde (TUREF TM27–TM45, EPSG:5253–5259)
yer alır. Her saha kendi yerel metrik analiz SRID'inde işlenir; kaynak SRID (örn. ED50)
asla kaybedilmez.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, Tuple

try:
    from pyproj import CRS, Proj, Transformer
    from pyproj.transformer import TransformerGroup
    HAS_PYPROJ = True
except ImportError:  # pragma: no cover - yerel saf-Python test ortamı desteği
    HAS_PYPROJ = False


# Türkiye TUREF 3° TM Dilimleri (Orta Meridyen -> EPSG)
TUREF_TM_ZONES: Dict[int, int] = {
    27: 5253,  # Trakya / Batı uç
    30: 5254,  # Batı Anadolu
    33: 5255,  # Orta Anadolu
    36: 5256,  # Orta-Doğu Anadolu / Çukurova
    39: 5257,  # Adıyaman ve çevresi
    42: 5258,  # Batman, Diyarbakır doğusu, Şırnak / Gabar
    45: 5259,  # En doğu uç
}


@dataclass(frozen=True)
class TransformResult:
    source_srid: int
    target_srid: int
    target_x: float
    target_y: float
    lon_4326: float
    lat_4326: float
    grid_convergence_deg: float
    pipeline_description: str
    estimated_accuracy_m: float


def select_turef_tm_srid(longitude_deg: float) -> int:
    """Verilen boylam için en uygun TUREF 3° TM EPSG kodunu seçer."""
    if not (25.0 <= longitude_deg <= 46.0):
        raise ValueError(f"Boylam Türkiye TUREF kapsamı dışında: {longitude_deg}")
    central_meridian = int(round(longitude_deg / 3.0) * 3)
    central_meridian = max(27, min(45, central_meridian))
    return TUREF_TM_ZONES[central_meridian]


def transform_point(
    raw_x: float,
    raw_y: float,
    source_srid: int,
    target_srid: int,
) -> TransformResult:
    """Kaynak CRS'ten hedef analiz CRS'ine ve EPSG:4326'ya dönüşüm yapar.

    Ayrıca kullanılacak PROJ dönüşüm zincirini, tahmini hata payını (m) ve
    meridyen yakınsamasını (grid convergence) hesaplar.
    """
    if not HAS_PYPROJ:
        raise RuntimeError(
            "CRS dönüşümü için 'pyproj' paketi gereklidir. Docker ETL konteynerinde çalıştırın."
        )

    tg = TransformerGroup(CRS.from_epsg(source_srid), CRS.from_epsg(target_srid), always_xy=True)
    best = tg.transformers[0]
    target_x, target_y = best.transform(raw_x, raw_y)

    to_4326 = Transformer.from_crs(
        CRS.from_epsg(target_srid), CRS.from_epsg(4326), always_xy=True
    )
    lon, lat = to_4326.transform(target_x, target_y)

    # Meridyen yakınsaması (Grid Convergence) hesabı
    proj = Proj(CRS.from_epsg(target_srid))
    factors = proj.get_factors(lon, lat)
    convergence = float(factors.meridian_convergence) if math.isfinite(factors.meridian_convergence) else 0.0

    accuracy = best.accuracy if (best.accuracy is not None and best.accuracy >= 0) else 2.0

    return TransformResult(
        source_srid=source_srid,
        target_srid=target_srid,
        target_x=float(target_x),
        target_y=float(target_y),
        lon_4326=float(lon),
        lat_4326=float(lat),
        grid_convergence_deg=round(convergence, 4),
        pipeline_description=best.description or f"EPSG:{source_srid} -> EPSG:{target_srid}",
        estimated_accuracy_m=round(float(accuracy), 3),
    )


def compare_ed50_transformations(
    raw_x: float,
    raw_y: float,
    source_srid: int,
    target_srid: int,
) -> Dict[str, Any]:
    """Varsayılan PROJ dönüşümü ile 3-parametre/farklı datum dönüşümü sapmasını ölçer."""
    if not HAS_PYPROJ:
        raise RuntimeError("pyproj gereklidir.")

    tg = TransformerGroup(CRS.from_epsg(source_srid), CRS.from_epsg(target_srid), always_xy=True)
    x1, y1 = tg.transformers[0].transform(raw_x, raw_y)

    # Karşılaştırma için ikinci aday dönüşüm (varsa) veya WGS84 üzerinden iki aşamalı dönüşüm
    if len(tg.transformers) > 1:
        x2, y2 = tg.transformers[1].transform(raw_x, raw_y)
        alt_desc = tg.transformers[1].description
    else:
        t_a = Transformer.from_crs(CRS.from_epsg(source_srid), CRS.from_epsg(4326), always_xy=True)
        t_b = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(target_srid), always_xy=True)
        lon, lat = t_a.transform(raw_x, raw_y)
        x2, y2 = t_b.transform(lon, lat)
        alt_desc = "2-step via EPSG:4326"

    dx = x1 - x2
    dy = y1 - y2
    radial = math.sqrt(dx * dx + dy * dy)
    return {
        "primary_pipeline": tg.transformers[0].description,
        "secondary_pipeline": alt_desc,
        "delta_easting_m": round(dx, 3),
        "delta_northing_m": round(dy, 3),
        "radial_diff_m": round(radial, 3),
    }


def project_wgs84_to_local(lon: float, lat: float, target_srid: int) -> Tuple[float, float]:
    """Coğrafi (lon, lat) noktasını yerel metrik SRID'e (Easting, Northing) çevirir."""
    if not HAS_PYPROJ:
        raise RuntimeError("pyproj gereklidir.")
    t = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(target_srid), always_xy=True)
    x, y = t.transform(lon, lat)
    return float(x), float(y)
