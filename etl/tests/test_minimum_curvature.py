"""Minimum Eğrilik (Minimum Curvature) ve WITSML doğrulama testleri."""

import math
import unittest
from pathlib import Path

from etl.src.adapters.volve_witsml import parse_witsml_trajectory_xml
from etl.src.geo.minimum_curvature import (
    SurveyStation,
    build_linestring_zm_wkt,
    compute_minimum_curvature,
    evaluate_against_reference,
)


SAMPLE_XML = Path(__file__).resolve().parents[2] / "data" / "sample" / "volve_sample_15_9_F12.xml"


class TestMinimumCurvature(unittest.TestCase):
    def test_vertical_well_and_tvdss_elevation_alignment(self) -> None:
        """İki farklı rakımlı kara kulesi (Gabar 1200m vs 1450m) aynı yeraltı kotunda aynı Z'yi verir."""
        well_a = compute_minimum_curvature(
            [SurveyStation(0.0, 0.0, 0.0), SurveyStation(2200.0, 0.0, 0.0)],
            rkb_elevation_m=1200.0,
        )
        well_b = compute_minimum_curvature(
            [SurveyStation(0.0, 0.0, 0.0), SurveyStation(2450.0, 0.0, 0.0)],
            rkb_elevation_m=1450.0,
        )
        # Her iki kuyu da deniz seviyesinin 1000 m altına inmiştir (TVDSS = 1000 m, Z = -1000 m)
        self.assertAlmostEqual(well_a[-1].tvdss_m, 1000.0, places=3)
        self.assertAlmostEqual(well_b[-1].tvdss_m, 1000.0, places=3)

    def test_analytical_quarter_circle_exactness(self) -> None:
        """Bağımsız analitik doğrulama: 0°->90° sabit eğrilikli 1000 m çeyrek çember yayı.
        Teorik çözüm: R = 2*L/pi = 636.61977 m -> TVD = R, North = R, East = 0.
        """
        arc_len = 1000.0
        expected_r = (2.0 * arc_len) / math.pi
        computed = compute_minimum_curvature(
            [SurveyStation(0.0, 0.0, 0.0), SurveyStation(arc_len, 90.0, 0.0)],
            rkb_elevation_m=0.0,
        )
        self.assertAlmostEqual(computed[-1].tvd_m, expected_r, places=4)
        self.assertAlmostEqual(computed[-1].north_m, expected_r, places=4)
        self.assertAlmostEqual(computed[-1].east_m, 0.0, places=6)

    def test_volve_witsml_reference_accuracy(self) -> None:
        """WITSML 1.4.1 XML dosyasını okuyup referans (N, E, TVD) ile MAE < 0.25 m olduğunu doğrular."""
        stations, ref_netvd = parse_witsml_trajectory_xml(SAMPLE_XML)
        self.assertEqual(len(stations), 9)
        self.assertEqual(len(ref_netvd), 9)

        computed = compute_minimum_curvature(stations, rkb_elevation_m=54.9)
        metrics = evaluate_against_reference(computed, ref_netvd)

        self.assertLess(metrics["mae_3d_m"], 0.25, f"Hata beklenenden yüksek: {metrics}")
        self.assertLess(metrics["max_3d_error_m"], 0.50, f"Maksimum hata yüksek: {metrics}")

    def test_linestring_zm_wkt_format(self) -> None:
        computed = compute_minimum_curvature(
            [SurveyStation(0.0, 0.0, 0.0), SurveyStation(500.0, 0.0, 0.0)],
            rkb_elevation_m=800.0,
        )
        wkt = build_linestring_zm_wkt(computed, surface_easting_m=500000.0, surface_northing_m=4150000.0)
        self.assertTrue(wkt.startswith("LINESTRING ZM ("))
        # İlk nokta: Z = -(0 - 800) = +800.000, M = 0.000
        self.assertIn("500000.000 4150000.000 800.000 0.000", wkt)
        # İkinci nokta: Z = -(500 - 800) = +300.000, M = 500.000
        self.assertIn("500000.000 4150000.000 300.000 500.000", wkt)


if __name__ == "__main__":
    unittest.main()
