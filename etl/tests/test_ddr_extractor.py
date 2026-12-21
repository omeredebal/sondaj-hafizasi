"""Türkçe ve İngilizce DDR Olay Çıkarıcı Precision / Recall / F1 Doğrulama Testleri."""

import unittest

from etl.src.nlp.ddr_event_extractor import evaluate_extractor_metrics, extract_drilling_event


LABELED_BENCHMARK = [
    # Türkçe pozitif örnekler
    {"lang": "tr", "npt_hours": 24, "expected_type": "LOST_CIRCULATION",
     "text": "Garzan kireçtaşında 2140 m'de tam kayıp sirkülasyon gözlendi, 30 m3 LCM basıldı."},
    {"lang": "tr", "npt_hours": 14, "expected_type": "LOST_CIRCULATION",
     "text": "Kısmi çamur kaçağı gelişti, dönüş kaybı nedeniyle debi düşürüldü."},
    {"lang": "tr", "npt_hours": 36, "expected_type": "STUCK_PIPE",
     "text": "Mardin zonunda diferansiyel sıkışma kaynaklı boru sıkışması oluştu, 8 saat jar vuruldu."},
    {"lang": "tr", "npt_hours": 18, "expected_type": "STUCK_PIPE",
     "text": "Manoeuvre esnasında dizi sıkıştı, petrol hapı pompalandı."},
    {"lang": "tr", "npt_hours": 12, "expected_type": "WELLBORE_COLLAPSE",
     "text": "Germav şeylinde kuyu duvarı göçmesi ve yoğun kavlama nedeniyle tarama yapıldı."},
    {"lang": "tr", "npt_hours": 9, "expected_type": "WELLBORE_COLLAPSE",
     "text": "1650 m'de kuyu daralması ve şeyl şişmesi gözlendi."},
    {"lang": "tr", "npt_hours": 28, "expected_type": "KICK",
     "text": "Karaboğaz formasyonunda gaz gelişi oldu, BOP kapatıldı ve kuyu kontrolü uygulandı."},
    {"lang": "tr", "npt_hours": 20, "expected_type": "KICK",
     "text": "Yüksek basınç zonu kesildi, kuyu akışı tespit edilerek çamur ağırlaştırıldı."},
    # İngilizce (Volve) pozitif örnekler
    {"lang": "en", "npt_hours": 18, "expected_type": "LOST_CIRCULATION",
     "text": "Severe mud losses in Shetland chalk. Pumped LCM pill to cure losses."},
    {"lang": "en", "npt_hours": 10, "expected_type": "LOST_CIRCULATION",
     "text": "Total losses at 2210m MD with no returns at surface."},
    {"lang": "en", "npt_hours": 30, "expected_type": "STUCK_PIPE",
     "text": "Differential sticking across Hugin sandstone; performed jarring operations."},
    {"lang": "en", "npt_hours": 15, "expected_type": "WELLBORE_COLLAPSE",
     "text": "Tight hole and heavy cavings across Draupne shale, back-reaming required."},
    {"lang": "en", "npt_hours": 25, "expected_type": "KICK",
     "text": "Gas kick observed while drilling, shut-in well and circulated influx out."},
    # Negatif (normal rutin sondaj — NPT olayı üretmemeli!)
    {"lang": "tr", "npt_hours": 0, "expected_type": "",
     "text": "8.5 inç matkapla 2010 m'den 2095 m'ye normal delme yapıldı, parametreler stabil."},
    {"lang": "tr", "npt_hours": 0, "expected_type": "",
     "text": "Muhafaza borusu indirildi ve çimentolama operasyonu sorunsuz tamamlandı."},
    {"lang": "en", "npt_hours": 0, "expected_type": "",
     "text": "Drilled ahead from 1800m to 1920m with good ROP and clean shakers."},
]


class TestDdrExtractor(unittest.TestCase):
    def test_iadc_code_takes_priority(self) -> None:
        ev = extract_drilling_event(
            raw_text="Belirsiz serbest metin açıklaması",
            iadc_code="LC",
            language_code="tr",
            npt_hours=15.0,
        )
        self.assertIsNotNone(ev)
        assert ev is not None
        self.assertEqual(ev.event_type, "LOST_CIRCULATION")
        self.assertEqual(ev.extraction_method, "IADC_CODE")
        self.assertEqual(ev.confidence, 1.0)

    def test_precision_recall_f1_benchmark(self) -> None:
        metrics = evaluate_extractor_metrics(LABELED_BENCHMARK)
        self.assertGreaterEqual(metrics["precision"], 0.90, f"Düşük precision: {metrics}")
        self.assertGreaterEqual(metrics["recall"], 0.90, f"Düşük recall: {metrics}")
        self.assertGreaterEqual(metrics["f1"], 0.90, f"Düşük F1: {metrics}")


if __name__ == "__main__":
    unittest.main()
