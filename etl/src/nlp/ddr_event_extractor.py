"""Katmanlı Türkçe ve İngilizce Günlük Sondaj Raporu (DDR) Olay Çıkarıcı.

Kara kutu bir model yerine şeffaf ve mühendis tarafından denetlenebilir iki aşama kullanılır:
  1) Standart IADC kodu varsa doğrudan eşleme (confidence = 1.0)
  2) Sondaj terminolojisine özel Türkçe + İngilizce deterministik kural/regex motoru
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from etl.src.nlp.iadc_codes import IADC_CODE_MAP


@dataclass(frozen=True)
class ExtractedEvent:
    event_type: str
    iadc_code: str
    severity: str
    extraction_method: str
    confidence: float
    matched_pattern: str


# (event_type, iadc_code, patterns_tr, patterns_en, base_severity)
EVENT_RULES: List[Tuple[str, str, List[str], List[str], str]] = [
    (
        "KICK",
        "GK",
        [
            r"gaz\s+geli[şs]i",
            r"kuyu\s+ak[ıi][şs][ıi]",
            r"bop\s+kapat[ıi]ld[ıi]",
            r"y[üu]ksek\s+bas[ıi]n[çc]\s+(zonu|geli[şs]i)",
            r"\bkick\b",
            r"kuyu\s+kontrol[üu]\s+uyguland[ıi]",
        ],
        [
            r"\bgas\s+kick\b",
            r"\bwell\s+kick\b",
            r"\binflux\b",
            r"\bshut[\s-]in\s+well\b",
            r"\bbop\s+closed\b",
            r"\bwell\s+control\b",
        ],
        "CRITICAL",
    ),
    (
        "STUCK_PIPE",
        "SP",
        [
            r"boru\s+s[ıi]k[ıi][şs]mas[ıi]",
            r"dizi\s+s[ıi]k[ıi][şs]t[ıi]",
            r"tak[ıi]m\s+s[ıi]k[ıi][şs]",
            r"jar\s+vuruldu",
            r"kurtarma\s+(operasyonu|i[şs]lemi|\(fishing\))",
            r"diferansiyel\s+s[ıi]k[ıi][şs]ma",
        ],
        [
            r"\bstuck\s+pipe\b",
            r"\bpack[\s-]?off\b",
            r"\bdifferential\s+sticking\b",
            r"\bjarring\b",
            r"\bfishing\s+operation\b",
        ],
        "CRITICAL",
    ),
    (
        "LOST_CIRCULATION",
        "LC",
        [
            r"kay[ıi]p\s+sirk[üu]lasyon",
            r"[çc]amur\s+ka[çc]a[ğg][ıi]",
            r"(tam|k[ıi]smi|a[ğg][ıi]r|ani)\s+ka[çc]ak",
            r"lcm\s+(bas[ıi]ld[ıi]|hap[ıi]|pompaland[ıi])",
            r"d[öo]n[üu][şs]\s+kayb[ıi]",
            r"sirk[üu]lasyon\s+kayb[ıi]",
        ],
        [
            r"\blost\s+circulation\b",
            r"\bmud\s+loss(es)?\b",
            r"\b(total|partial|severe)\s+loss(es)?\b",
            r"\blcm\s+(pill|pumped|spotted)\b",
            r"\bno\s+returns\b",
        ],
        "HIGH",
    ),
    (
        "WELLBORE_COLLAPSE",
        "WC",
        [
            r"kuyu\s+(duvar[ıi]\s+)?g[öo][çc]me",
            r"duvar\s+g[öo][çc]mesi",
            r"kuyu\s+daralmas[ıi]",
            r"kavlama",
            r"tarama\s+(yap[ıi]ld[ıi]|gerekti)",
            r"[şs]eyl\s+[şs]i[şs]mesi",
            r"a[şs][ıi]r[ıi]\s+tork\s+ve\s+s[üu]r[üu]klenme",
        ],
        [
            r"\bwellbore\s+(collapse|instability)\b",
            r"\bcavings?\b",
            r"\btight\s+hole\b",
            r"\bsloughing\s+shale\b",
            r"\bback[\s-]?reaming\b",
            r"\boverpull\b",
        ],
        "HIGH",
    ),
]


def _adjust_severity(base_severity: str, text_lower: str, npt_hours: float) -> str:
    """NPT süresi ve metindeki şiddet belirteçlerine göre kademeyi günceller."""
    if base_severity == "CRITICAL":
        return "CRITICAL"
    if npt_hours >= 24.0 or any(w in text_lower for w in ("tam kaçak", "total loss", "ağır", "severe", "acil")):
        return "CRITICAL" if base_severity == "HIGH" and npt_hours >= 36.0 else "HIGH"
    if npt_hours <= 4.0 and any(w in text_lower for w in ("kısmi", "hafif", "partial", "minor", "slight")):
        return "MEDIUM"
    return base_severity


def extract_drilling_event(
    raw_text: str,
    iadc_code: Optional[str] = None,
    language_code: str = "tr",
    npt_hours: float = 0.0,
) -> Optional[ExtractedEvent]:
    """DDR satırından standart sondaj risk olayını çıkarır."""
    text_lower = (raw_text or "").lower()

    # 1. Aşama: Doğrudan IADC kodu varsa
    if iadc_code:
        code_clean = iadc_code.strip().upper()
        if code_clean in IADC_CODE_MAP:
            ev_type, base_sev = IADC_CODE_MAP[code_clean]
            sev = _adjust_severity(base_sev, text_lower, npt_hours)
            return ExtractedEvent(
                event_type=ev_type,
                iadc_code=code_clean,
                severity=sev,
                extraction_method="IADC_CODE",
                confidence=1.0,
                matched_pattern=f"IADC:{code_clean}",
            )

    # 2. Aşama: Deterministik kural / regex motoru
    for ev_type, default_iadc, patterns_tr, patterns_en, base_sev in EVENT_RULES:
        ordered_patterns = (patterns_tr + patterns_en) if language_code == "tr" else (patterns_en + patterns_tr)
        for pat in ordered_patterns:
            if re.search(pat, text_lower, flags=re.IGNORECASE):
                sev = _adjust_severity(base_sev, text_lower, npt_hours)
                method = "RULE_TR" if pat in patterns_tr else "RULE_EN"
                return ExtractedEvent(
                    event_type=ev_type,
                    iadc_code=default_iadc,
                    severity=sev,
                    extraction_method=method,
                    confidence=0.92,
                    matched_pattern=pat,
                )

    return None


def evaluate_extractor_metrics(
    labeled_samples: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Etiketli örnek kümesi üzerinde mikro Precision / Recall / F1 hesaplar."""
    tp = fp = fn = 0
    for item in labeled_samples:
        expected = item.get("expected_type") or None
        pred = extract_drilling_event(
            raw_text=item["text"],
            iadc_code=item.get("iadc_code"),
            language_code=item.get("lang", "tr"),
            npt_hours=float(item.get("npt_hours", 0.0)),
        )
        predicted = pred.event_type if pred else None

        if expected and predicted == expected:
            tp += 1
        elif predicted and predicted != expected:
            fp += 1
            if expected:
                fn += 1
        elif expected and not predicted:
            fn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "samples": len(labeled_samples),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }
