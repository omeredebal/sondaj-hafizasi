"""Güneydoğu Anadolu Kara Sondajı Sentetik Veri ve Türkçe DDR Üreteci.

ÖNEMLİ: Üretilen tüm kuyular ve raporlar %100 SENTETİKTİR (`is_synthetic = true`).
Hiçbir gerçek TPAO/TPIC kuyu koordinatı veya gizli operasyonel veri içermez.

Sahalar ve Yerel TUREF 3° TM Analiz SRID'leri:
  1) GABAR-SYN    (Şırnak bölgesi)   -> Kaynak: ED50 UTM 38N (23038), Analiz: TUREF TM42 (5258)
  2) BATMAN-SYN   (Batman bölgesi)   -> Kaynak: ED50 UTM 37N (23037), Analiz: TUREF TM42 (5258)
  3) ADIYAMAN-SYN (Adıyaman bölgesi) -> Kaynak: ED50 UTM 37N (23037), Analiz: TUREF TM39 (5257)
  4) TRAKYA-SYN   (Lüleburgaz/Trakya)-> Kaynak: ED50 UTM 35N (23035), Analiz: TUREF TM27 (5253)
"""

from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List


SEED = 20261221


def _build_deviated_stations(
    kickoff_md: float,
    max_inc: float,
    target_azi: float,
    td_md: float,
) -> List[Dict[str, float]]:
    stations = [{"md": 0.0, "inc": 0.0, "azi": 0.0}]
    md = 250.0
    while md < td_md:
        if md <= kickoff_md:
            inc = round(random.uniform(0.2, 1.4), 2)
        elif md <= kickoff_md + 900.0:
            frac = (md - kickoff_md) / 900.0
            inc = round(max_inc * frac, 2)
        else:
            inc = round(max(4.0, max_inc * 0.85), 2)
        azi = round((target_azi + random.uniform(-3.0, 3.0)) % 360.0, 2)
        stations.append({"md": md, "inc": inc, "azi": azi})
        md += 250.0
    stations.append({"md": td_md, "inc": round(max(3.0, max_inc * 0.7), 2), "azi": target_azi})
    return stations


def _turkish_ddr_templates() -> Dict[str, List[Dict]]:
    return {
        "Germav": [
            {
                "iadc_code": "WC",
                "npt": (8.0, 18.0),
                "mw": (1.28, 1.38),
                "text": "Germav şeyl formasyonunda kuyu duvarı göçmesi ve kavlama gözlendi; tarama yapıldı ve çamur ağırlığı {mw} SG seviyesine çıkarıldı.",
            },
            {
                "iadc_code": None,
                "npt": (6.0, 14.0),
                "mw": (1.30, 1.40),
                "text": "İlerleme sırasında aşırı tork ve sürüklenme ile kuyu daralması tespit edildi. Şeyl şişmesine karşı inhibisyon katkısı eklendi.",
            },
        ],
        "Garzan": [
            {
                "iadc_code": "LC",
                "npt": (12.0, 28.0),
                "mw": (1.18, 1.26),
                "text": "Garzan çatlaklı kireçtaşı zonunda kısmi kayıp sirkülasyon gelişti (18 m3/saat çamur kaçağı). 25 m3 LCM hapı basıldı ve dönüş alındı.",
            },
            {
                "iadc_code": None,
                "npt": (16.0, 34.0),
                "mw": (1.16, 1.24),
                "text": "Garzan tavan geçişinde ani tam kaçak oluştu, dönüş kaybı yaşandı. Kaba lifli LCM basıldı ve kuyu statik izlemeye alındı.",
            },
        ],
        "Karaboğaz": [
            {
                "iadc_code": "GK",
                "npt": (18.0, 42.0),
                "mw": (1.36, 1.48),
                "text": "Karaboğaz yüksek basınç zonunda gaz gelişi ve kuyu akışı tespit edildi. BOP kapatıldı, kuyu kontrolü uygulandı ve çamur {mw} SG'ye ağırlaştırıldı.",
            },
        ],
        "Mardin Grubu": [
            {
                "iadc_code": "LC",
                "npt": (20.0, 48.0),
                "mw": (1.14, 1.22),
                "text": "Mardin Grubu karstik dolomitik kireçtaşında ağır çamur kaçağı ve tam kayıp sirkülasyon oluştu. Çift kademeli LCM pompalandı.",
            },
            {
                "iadc_code": "SP",
                "npt": (24.0, 56.0),
                "mw": (1.20, 1.32),
                "text": "Mardin karbonat geçişinde diferansiyel sıkışma sonucu boru sıkışması yaşandı. 9 saat boyunca jar vuruldu, dizi serbest bırakıldı.",
            },
            {
                "iadc_code": None,
                "npt": (14.0, 30.0),
                "mw": (1.15, 1.25),
                "text": "Kırıklı Mardin kireçtaşında sirkülasyon kaybı gelişti; 30 m3 orta taneli LCM basıldı ve delme parametreleri düşürüldü.",
            },
        ],
        "Derdere": [
            {
                "iadc_code": "SP",
                "npt": (18.0, 40.0),
                "mw": (1.24, 1.34),
                "text": "Derdere derin karbonat kesiminde takım sıkışması gelişti. Petrol hapı basılıp jar vuruldu, kurtarma operasyonu gerekmeden serbest kaldı.",
            },
        ],
        # Trakya Doğal Gaz Havzası formasyon şablonları
        "Danişmen": [
            {
                "iadc_code": "WC",
                "npt": (6.0, 14.0),
                "mw": (1.22, 1.32),
                "text": "Danişmen killi şeyl kesiminde şeyl şişmesi ve kuyu daralması gözlendi; KCl/polimer katkısı artırılıp tarama yapıldı.",
            },
        ],
        "Osmancık": [
            {
                "iadc_code": "LC",
                "npt": (10.0, 22.0),
                "mw": (1.16, 1.24),
                "text": "Osmancık kumtaşı seviyesinde kısmi çamur kaçağı gelişti (14 m3/saat). İnce taneli LCM basıldı ve sirkülasyon normale döndü.",
            },
        ],
        "Mezardere": [
            {
                "iadc_code": "GK",
                "npt": (16.0, 36.0),
                "mw": (1.42, 1.56),
                "text": "Mezardere aşırı basınçlı şeyl geçişinde gaz gelişi ve kuyu akışı gözlendi. BOP kapatıldı, kuyu kontrolü uygulanarak çamur {mw} SG'ye çıkarıldı.",
            },
            {
                "iadc_code": None,
                "npt": (10.0, 20.0),
                "mw": (1.38, 1.48),
                "text": "Mezardere şeylinde kuyu duvarı göçmesi ve yoğun kavlama oluştu; geri tarama yapılarak delik temizlendi.",
            },
        ],
        "Hamitabat": [
            {
                "iadc_code": "GK",
                "npt": (22.0, 44.0),
                "mw": (1.50, 1.64),
                "text": "Hamitabat doğal gaz rezervuar kumtaşında yüksek basınç zonu kesildi, gaz gelişi nedeniyle BOP kapatılıp kuyu kontrolü uygulandı.",
            },
            {
                "iadc_code": "SP",
                "npt": (20.0, 38.0),
                "mw": (1.46, 1.58),
                "text": "Hamitabat derin kumtaşında yüksek çamur ağırlığı altında diferansiyel sıkışma sonucu boru sıkışması yaşandı; 7 saat jar vuruldu.",
            },
        ],
    }


def generate_dataset(output_path: Path) -> Dict:
    random.seed(SEED)
    templates = _turkish_ddr_templates()

    fields = [
        {
            "field_code": "GABAR-SYN",
            "name": "Gabar Dağlık Kara Sahası (Sentetik TPIC Senaryosu)",
            "region_code": "SIRNAK",
            "analysis_srid": 5258,  # TUREF / TM42
            "center_lon": 42.32,
            "center_lat": 37.45,
            "expected_bbox": [41.5, 36.9, 43.2, 38.0],
            "description": "Yüksek rakım farklılıklarına sahip (RKB 1.180–1.520 m) dağlık kara sondajı senaryosu. Kaynak: ED50 UTM 38N (23038) -> TUREF TM42 (5258).",
            "raw_srid": 23038,
            "base_raw_x": 263000.0,
            "base_raw_y": 4148500.0,
            "rkb_range": (1180.0, 1520.0),
            "rigs": ["TP1500-KY1", "TP1500-SO1", "TP1500-NS1"],
            "well_prefix": "GBR",
            "well_count": 5,
        },
        {
            "field_code": "BATMAN-SYN",
            "name": "Batman Kara Sahası (Sentetik TPIC Senaryosu)",
            "region_code": "BATMAN",
            "analysis_srid": 5258,  # TUREF / TM42
            "center_lon": 41.13,
            "center_lat": 37.88,
            "expected_bbox": [40.4, 37.3, 41.9, 38.4],
            "description": "Güneydoğu Anadolu klasik karbonat rezervuar sahası. Kaynak: ED50 UTM 37N (23037) -> TUREF TM42 (5258) dilim geçişi testi.",
            "raw_srid": 23037,
            "base_raw_x": 687500.0,
            "base_raw_y": 4195000.0,
            "rkb_range": (640.0, 725.0),
            "rigs": ["TP1000-BTM", "TP1500-KY1"],
            "well_prefix": "BTM",
            "well_count": 4,
        },
        {
            "field_code": "ADIYAMAN-SYN",
            "name": "Adıyaman Kara Sahası (Sentetik TPIC Senaryosu)",
            "region_code": "ADIYAMAN",
            "analysis_srid": 5257,  # TUREF / TM39
            "center_lon": 38.28,
            "center_lat": 37.76,
            "expected_bbox": [37.5, 37.2, 39.1, 38.3],
            "description": "Adıyaman Bölge Müdürlüğü RLS ve TM39 (EPSG:5257) doğrulama sahası. Kaynak: ED50 UTM 37N (23037) -> TUREF TM39 (5257).",
            "raw_srid": 23037,
            "base_raw_x": 436500.0,
            "base_raw_y": 4180000.0,
            "rkb_range": (720.0, 860.0),
            "rigs": ["TP1000-ADY"],
            "well_prefix": "ADY",
            "well_count": 3,
            "basin": "SE_ANATOLIA",
        },
        {
            "field_code": "TRAKYA-SYN",
            "name": "Trakya Doğal Gaz Sahası (Sentetik TPIC Senaryosu)",
            "region_code": "TRAKYA",
            "analysis_srid": 5253,  # TUREF / TM27
            "center_lon": 27.35,
            "center_lat": 41.40,
            "expected_bbox": [26.6, 40.9, 28.1, 41.9],
            "description": "Trakya Havzası doğal gaz sondajı ve en batı TUREF TM27 (EPSG:5253) senaryosu. Kaynak: ED50 UTM 35N (23035) -> TUREF TM27 (5253).",
            "raw_srid": 23035,
            "base_raw_x": 529200.0,
            "base_raw_y": 4583500.0,
            "rkb_range": (68.0, 142.0),
            "rigs": ["TP1000-TRK", "TP1500-TRK"],
            "well_prefix": "TRK",
            "well_count": 4,
            "basin": "THRACE",
        },
    ]

    wells_out = []
    planned_out = []

    for fld in fields:
        if fld.get("basin") == "THRACE":
            form_tvdss = [
                ("Danişmen", 450.0, 1050.0, "Killi Kumtaşı / Şeyl"),
                ("Osmancık", 1050.0, 1650.0, "Deltaik Kumtaşı"),
                ("Mezardere", 1650.0, 2350.0, "Aşırı Basınçlı Şeyl"),
                ("Hamitabat", 2350.0, 2950.0, "Doğal Gaz Rezervuar Kumtaşı"),
            ]
            target_label = "Hamitabat doğal gaz rezervuarı"
        else:
            form_tvdss = [
                ("Germav", 200.0, 950.0, "Şeyl / Marn"),
                ("Garzan", 950.0, 1450.0, "Çatlaklı Kireçtaşı"),
                ("Karaboğaz", 1450.0, 1700.0, "Bitümlü Kireçtaşı / Çört"),
                ("Mardin Grubu", 1700.0, 2350.0, "Dolomitik Kireçtaşı"),
                ("Derdere", 2350.0, 2750.0, "Derin Karbonat"),
            ]
            target_label = "Mardin Grubu"

        for idx in range(1, fld["well_count"] + 1):
            # Komşu (offset) kuyular 350m - 1200m yanal aralıkta kümelensin
            offset_x = round(random.uniform(-900.0, 900.0), 1)
            offset_y = round(random.uniform(-900.0, 900.0), 1)
            rkb = round(random.uniform(*fld["rkb_range"]), 1)
            ground = round(rkb - 8.5, 1)

            max_inc = round(random.uniform(8.0, 26.0), 1)
            azi = round(random.uniform(30.0, 330.0), 1)
            # TVD ~ rkb + 2750 => MD biraz daha uzun
            td_md = round((rkb + 2750.0) * 1.07 / 50.0) * 50.0
            stations = _build_deviated_stations(kickoff_md=650.0, max_inc=max_inc, target_azi=azi, td_md=td_md)

            formation_tops = []
            for fname, top_tvdss, base_tvdss, lith in form_tvdss:
                # Yaklaşık eğim faktörü (1.03) ile MD hesabı
                top_md = round(max(100.0, (top_tvdss + rkb) * 1.03), 1)
                base_md = round(min(td_md, (base_tvdss + rkb) * 1.03), 1)
                if top_md < td_md - 50:
                    formation_tops.append(
                        {
                            "formation_name": fname,
                            "top_md_m": top_md,
                            "base_md_m": base_md,
                            "lithology": lith,
                        }
                    )

            spud = date(2023 + (idx % 3), 1 + (idx * 2 % 11), 5 + (idx * 3 % 20))
            ddr_records = []
            # Her kuyuda 3-5 gerçekçi Türkçe DDR NPT olayı üret
            if fld.get("basin") == "THRACE":
                selected_forms = ["Danişmen", "Osmancık", "Mezardere", "Hamitabat"]
            else:
                selected_forms = ["Germav", "Garzan", "Mardin Grubu"]
                if idx % 2 == 0:
                    selected_forms.append("Karaboğaz")
                if idx % 3 == 0:
                    selected_forms.append("Derdere")

            for day_offset, fname in enumerate(selected_forms, start=1):
                ft_match = next((x for x in formation_tops if x["formation_name"] == fname), None)
                if not ft_match:
                    continue
                tpl = random.choice(templates[fname])
                md_ev = round(random.uniform(ft_match["top_md_m"] + 30.0, ft_match["base_md_m"] - 30.0), 1)
                mw = round(random.uniform(*tpl["mw"]), 2)
                npt = round(random.uniform(*tpl["npt"]), 1)
                ddr_records.append(
                    {
                        "report_date": (spud + timedelta(days=day_offset * 14)).isoformat(),
                        "md_start_m": md_ev,
                        "md_end_m": round(md_ev + random.uniform(5.0, 25.0), 1),
                        "iadc_code": tpl["iadc_code"],
                        "npt_hours": npt,
                        "mud_weight_sg": mw,
                        "raw_text": tpl["text"].format(mw=mw),
                    }
                )

            uwi = f"TR-SYN-{fld['well_prefix']}-{idx:03d}"
            wells_out.append(
                {
                    "field_code": fld["field_code"],
                    "uwi": uwi,
                    "well_name": f"{fld['well_prefix']}-{idx} (Sentetik)",
                    "wellbore_name": f"{fld['well_prefix']}-{idx}-A",
                    "operator_name": "TPIC / TPAO (Sentetik)",
                    "rig_code": fld["rigs"][(idx - 1) % len(fld["rigs"])],
                    "rkb_elevation_m": rkb,
                    "ground_elevation_m": ground,
                    "raw_srid": fld["raw_srid"],
                    "raw_x": round(fld["base_raw_x"] + offset_x, 2),
                    "raw_y": round(fld["base_raw_y"] + offset_y, 2),
                    "spud_date": spud.isoformat(),
                    "completion_date": (spud + timedelta(days=95)).isoformat(),
                    "stations": stations,
                    "formation_tops": formation_tops,
                    "ddr_records": ddr_records,
                }
            )

        # Her saha için 2 karşılaştırılabilir plan:
        #   Plan 01: Mevcut komşu kuyuların merkezinden geçen standart hedef yörüngesi (yüksek risk)
        #   Plan 02-ALT: Riskli zondan uzaklaştırılmış alternatif yörünge (düşük risk karşılaştırması)
        plan_rkb = round((fld["rkb_range"][0] + fld["rkb_range"][1]) / 2.0, 1)
        max_target_tvdss = 2900.0 if fld.get("basin") == "THRACE" else 2700.0
        plan_td = round((plan_rkb + max_target_tvdss) * 1.05 / 50.0) * 50.0
        planned_out.append(
            {
                "field_code": fld["field_code"],
                "plan_name": f"{fld['well_prefix']}-PLAN-2026-01",
                "description": f"{fld['name']} için {target_label} hedefli birincil kuyu planı.",
                "rkb_elevation_m": plan_rkb,
                "raw_srid": fld["raw_srid"],
                "raw_x": fld["base_raw_x"] + 120.0,
                "raw_y": fld["base_raw_y"] - 80.0,
                "stations": _build_deviated_stations(kickoff_md=600.0, max_inc=18.0, target_azi=135.0, td_md=plan_td),
            }
        )
        planned_out.append(
            {
                "field_code": fld["field_code"],
                "plan_name": f"{fld['well_prefix']}-PLAN-2026-02-ALT",
                "description": f"Yüksek NPT zonlarından kaçınmak için kuzeydoğuya kaydırılmış alternatif {target_label} yörüngesi.",
                "rkb_elevation_m": round(plan_rkb - 25.0, 1),
                "raw_srid": fld["raw_srid"],
                "raw_x": fld["base_raw_x"] + 1150.0,
                "raw_y": fld["base_raw_y"] + 950.0,
                "stations": _build_deviated_stations(kickoff_md=750.0, max_inc=14.0, target_azi=48.0, td_md=plan_td - 100.0),
            }
        )

    dataset = {
        "metadata": {
            "is_synthetic": True,
            "notice": "Bu veri seti eğitim ve portföy amaçlı üretilmiştir; resmî TPIC/TPAO verisi içermez.",
            "seed": SEED,
        },
        "fields": [
            {k: v for k, v in f.items() if k not in ("raw_srid", "base_raw_x", "base_raw_y", "rkb_range", "rigs", "well_prefix", "well_count", "basin")}
            for f in fields
        ],
        "wells": wells_out,
        "planned_wells": planned_out,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(dataset, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Sentetik Türkiye veri seti oluşturuldu: {output_path} ({len(wells_out)} kuyu, {len(planned_out)} plan)")
    return dataset


if __name__ == "__main__":
    default_out = Path(__file__).resolve().parents[1] / "data" / "raw" / "turkey_synthetic" / "turkey_onshore_synthetic.json"
    generate_dataset(default_out)
