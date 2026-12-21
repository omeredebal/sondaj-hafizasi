"""Minimum Eğrilik (Minimum Curvature) 3B kuyu yörüngesi hesaplama modülü.

Petrol mühendisliğinde sapma istasyonlarından (MD, Inclination, Azimuth)
3B yerel ofsetleri (North, East, TVD, TVDSS) ve Dogleg Severity (DLS) üretir.
PostGIS standardımız:
    X = Kuyu başı Easting + east_m
    Y = Kuyu başı Northing + north_m
    Z = -tvdss_m  (yani RKB - TVD; deniz seviyesinin altı negatif)
    M = md_m      (ölçülen derinlik, ST_LocateAlong anahtarı)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, List, Tuple


@dataclass(frozen=True)
class SurveyStation:
    md_m: float
    inc_deg: float
    azi_deg: float


@dataclass(frozen=True)
class ComputedStation:
    md_m: float
    inc_deg: float
    azi_deg: float
    north_m: float
    east_m: float
    tvd_m: float
    tvdss_m: float
    dls_deg_30m: float


def compute_minimum_curvature(
    stations: Iterable[SurveyStation],
    rkb_elevation_m: float,
    grid_convergence_deg: float = 0.0,
) -> List[ComputedStation]:
    """Minimum Curvature yöntemiyle kuyu yörüngesini hesaplar.

    Parametreler:
        stations: (md_m, inc_deg, azi_deg) istasyon listesi.
        rkb_elevation_m: Kule döner masasının (RKB) ortalama deniz seviyesinden (MSL) yüksekliği (m).
        grid_convergence_deg: True North -> Grid North meridyen yakınsaması düzeltmesi (derece).
    """
    ordered = sorted(stations, key=lambda s: s.md_m)
    if len(ordered) < 2:
        raise ValueError("Minimum eğrilik hesabı için en az 2 sapma istasyonu gereklidir.")

    results: List[ComputedStation] = []

    first = ordered[0]
    # İlk istasyon yüzeye (0 m) eşit değilse düşey başlangıç varsayımıyla TVD = first.md_m alınır
    n_cum = 0.0
    e_cum = 0.0
    tvd_cum = first.md_m

    results.append(
        ComputedStation(
            md_m=first.md_m,
            inc_deg=first.inc_deg,
            azi_deg=first.azi_deg,
            north_m=n_cum,
            east_m=e_cum,
            tvd_m=tvd_cum,
            tvdss_m=tvd_cum - rkb_elevation_m,
            dls_deg_30m=0.0,
        )
    )

    for prev, curr in zip(ordered, ordered[1:]):
        dmd = curr.md_m - prev.md_m
        if dmd <= 0.0:
            raise ValueError(
                f"Ölçülen derinlik (MD) kesin monoton artmalıdır: {prev.md_m} -> {curr.md_m}"
            )

        i1 = math.radians(prev.inc_deg)
        i2 = math.radians(curr.inc_deg)
        a1 = math.radians((prev.azi_deg - grid_convergence_deg) % 360.0)
        a2 = math.radians((curr.azi_deg - grid_convergence_deg) % 360.0)

        cos_beta = math.cos(i2 - i1) - math.sin(i1) * math.sin(i2) * (1.0 - math.cos(a2 - a1))
        cos_beta = max(-1.0, min(1.0, cos_beta))
        beta = math.acos(cos_beta)

        ratio_factor = 1.0 if beta < 1e-7 else (2.0 / beta) * math.tan(beta / 2.0)

        dn = (dmd / 2.0) * (math.sin(i1) * math.cos(a1) + math.sin(i2) * math.cos(a2)) * ratio_factor
        de = (dmd / 2.0) * (math.sin(i1) * math.sin(a1) + math.sin(i2) * math.sin(a2)) * ratio_factor
        dtvd = (dmd / 2.0) * (math.cos(i1) + math.cos(i2)) * ratio_factor

        n_cum += dn
        e_cum += de
        tvd_cum += dtvd
        dls = (math.degrees(beta) / dmd) * 30.0

        results.append(
            ComputedStation(
                md_m=curr.md_m,
                inc_deg=curr.inc_deg,
                azi_deg=curr.azi_deg,
                north_m=n_cum,
                east_m=e_cum,
                tvd_m=tvd_cum,
                tvdss_m=tvd_cum - rkb_elevation_m,
                dls_deg_30m=dls,
            )
        )

    return results


def build_linestring_zm_wkt(
    computed_stations: List[ComputedStation],
    surface_easting_m: float,
    surface_northing_m: float,
) -> str:
    """PostGIS için WKT formatında LINESTRING ZM üretir (Z = -TVDSS, M = MD)."""
    coords = []
    for st in computed_stations:
        x = surface_easting_m + st.east_m
        y = surface_northing_m + st.north_m
        z = -st.tvdss_m
        m = st.md_m
        coords.append(f"{x:.3f} {y:.3f} {z:.3f} {m:.3f}")
    return f"LINESTRING ZM ({', '.join(coords)})"


def evaluate_against_reference(
    computed: List[ComputedStation],
    reference_xyz: List[Tuple[float, float, float]],
) -> dict:
    """Hesaplanan (north, east, tvd) çıktısını referans değerlerle kıyaslar (MAE, RMSE, Max)."""
    if len(computed) != len(reference_xyz):
        raise ValueError("Hesaplanan ve referans istasyon sayıları eşit olmalıdır.")

    errs_3d = []
    errs_tvd = []
    for st, (ref_n, ref_e, ref_tvd) in zip(computed, reference_xyz):
        dn = st.north_m - ref_n
        de = st.east_m - ref_e
        dt = st.tvd_m - ref_tvd
        errs_3d.append(math.sqrt(dn * dn + de * de + dt * dt))
        errs_tvd.append(abs(dt))

    n = len(errs_3d)
    mae = sum(errs_3d) / n
    rmse = math.sqrt(sum(e * e for e in errs_3d) / n)
    return {
        "station_count": n,
        "mae_3d_m": round(mae, 4),
        "rmse_3d_m": round(rmse, 4),
        "max_3d_error_m": round(max(errs_3d), 4),
        "max_tvd_error_m": round(max(errs_tvd), 4),
    }
