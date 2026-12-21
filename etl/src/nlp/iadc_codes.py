"""IADC standart NPT olay kodu eşlemeleri."""

from typing import Dict, Tuple

# IADC kodu -> (standart event_type, varsayılan şiddet)
IADC_CODE_MAP: Dict[str, Tuple[str, str]] = {
    "LC": ("LOST_CIRCULATION", "HIGH"),
    "SP": ("STUCK_PIPE", "CRITICAL"),
    "WC": ("WELLBORE_COLLAPSE", "HIGH"),
    "GK": ("KICK", "CRITICAL"),
    "KI": ("KICK", "CRITICAL"),
    "TH": ("WELLBORE_COLLAPSE", "MEDIUM"),
    "FI": ("STUCK_PIPE", "CRITICAL"),
    "DP": ("DRILL_STRING_FAILURE", "HIGH"),
    "MC": ("MUD_CONDITIONING", "LOW"),
}
