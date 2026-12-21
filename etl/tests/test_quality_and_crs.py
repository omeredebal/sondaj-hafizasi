"""TUREF 3° TM dilim seçimi ve ETL Veri Kalite Kapıları birim testleri."""

import unittest

from etl.src.geo.crs_manager import select_turef_tm_srid
from etl.src.geo.minimum_curvature import SurveyStation
from etl.src.quality.checks import (
    validate_event_depth,
    validate_geographic_bounds,
    validate_survey_stations,
)


class TestQualityAndCrs(unittest.TestCase):
    def test_turef_tm_zone_selection_across_turkey(self) -> None:
        # Trakya (~27.5°D) -> TM27 (5253)
        self.assertEqual(select_turef_tm_srid(27.5), 5253)
        # Adıyaman (~38.28°D) -> TM39 (5257)
        self.assertEqual(select_turef_tm_srid(38.28), 5257)
        # Batman (~41.13°D) -> TM42 (5258)
        self.assertEqual(select_turef_tm_srid(41.13), 5258)
        # Şırnak / Gabar (~42.32°D) -> TM42 (5258)
        self.assertEqual(select_turef_tm_srid(42.32), 5258)

    def test_non_monotonic_md_rejected(self) -> None:
        issues = validate_survey_stations(
            [
                SurveyStation(0.0, 0.0, 0.0),
                SurveyStation(500.0, 5.0, 120.0),
                SurveyStation(480.0, 6.0, 120.0),  # Hatalı: MD geri gitmiş
            ]
        )
        self.assertTrue(any(i.rule_name == "NON_MONOTONIC_MD" and i.severity == "REJECT" for i in issues))

    def test_event_depth_out_of_range_rejected(self) -> None:
        issue = validate_event_depth(md_m=4200.0, min_md_m=0.0, max_md_m=3500.0)
        self.assertIsNotNone(issue)
        assert issue is not None
        self.assertEqual(issue.rule_name, "EVENT_MD_OUT_OF_RANGE")

    def test_swapped_xy_caught_by_bbox(self) -> None:
        # Batman kutusu (40.4, 37.3, 41.9, 38.4); enlem ve boylam ters gelirse yakalanır
        issue = validate_geographic_bounds(lon=37.88, lat=41.13, expected_bbox=(40.4, 37.3, 41.9, 38.4))
        self.assertIsNotNone(issue)
        assert issue is not None
        self.assertEqual(issue.rule_name, "CRS_OUT_OF_BOUNDS")


if __name__ == "__main__":
    unittest.main()
