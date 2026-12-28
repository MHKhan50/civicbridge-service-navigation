"""Benazir Kafaalat navigator: what a household can expect, and how to confirm it officially.

    civicbridge bisp --pmt 30 --province punjab --lang ur-roman
    civicbridge bisp --no-survey

The rules are transcribed into rules/bisp.json with a source for every number and the date they were checked.
The navigator never decides: BISP decides from the NSER survey. It says what the published rules suggest, what to
do next through the official channels, and warns that nobody may charge money for registration or a survey.
Without a known PMT score it does not guess one.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

RULES = json.loads((Path(__file__).parent / "rules" / "bisp.json").read_text(encoding="utf-8"))

T = {
    "en": {
        "likely": "By the published rules, this household is likely eligible for Benazir Kafaalat (cut-off {c}).",
        "stipend": "The score is above the Kafaalat cut-off, but school-age children may still qualify for the "
        "Taleemi Wazaif education stipend (score {lo}-{hi}).",
        "unlikely": "By the published rules, a score of {s} is above the cut-off ({c}), so Kafaalat is unlikely.",
        "survey": "Without an NSER survey there is no PMT score, and BISP cannot assess the household. Ask the nearest "
        "BISP Tehsil office about the dynamic NSER survey.",
        "female": "Kafaalat is paid to a woman of the household with a valid CNIC.",
        "amount": "Amount: Rs {a:,} per quarter (Rs {b:,} from January 2027, as announced).",
        "confirm": "Only BISP can confirm. Check through: {c}.",
        "scam": "Nobody may charge money for BISP registration, the survey or an eligibility check. Report anyone "
        "who asks.",
        "change": "If the household's situation has changed (death, disability, loss of income), ask for the "
        "survey to be updated.",
        "checked": "Rules checked on {d}; thresholds change by board decision.",
    },
    "ur-roman": {
        "likely": "Shaya shuda qawaid ke mutabiq ye ghar Benazir Kafaalat ke liye ghaliban mustahiq hai (had {c}).",
        "stipend": "Score Kafaalat ki had se upar hai, lekin school jane wale bachche Taleemi Wazaif ke liye phir bhi "
        "mustahiq ho sakte hain (score {lo}-{hi}).",
        "unlikely": "Shaya shuda qawaid ke mutabiq {s} ka score had ({c}) se upar hai, is liye Kafaalat ka imkaan kam hai.",
        "survey": "NSER survey ke baghair PMT score nahi hota, aur BISP ghar ka jaiza nahi le sakta. Qareebi BISP "
        "Tehsil office se dynamic NSER survey ke baare mein poochein.",
        "female": "Kafaalat ghar ki aurat ko milti hai jis ka CNIC durust ho.",
        "amount": "Raqam: Rs {a:,} har teen mahine (January 2027 se Rs {b:,}, elaan ke mutabiq).",
        "confirm": "Tasdeeq sirf BISP kar sakta hai. Ye tareeqe hain: {c}.",
        "scam": "BISP registration, survey ya eligibility check ke koi paise nahi le sakta. Jo maange us ki shikayat "
        "karein.",
        "change": "Agar ghar ke halaat badle hain (wafaat, mazoori, aamdani khatam) to survey update karwane ka kahein.",
        "checked": "Qawaid {d} ko check kiye gaye; had board ke faisle se badalti hai.",
    },
}
CHECKS_UR = [
    "apna CNIC number (dashes ke baghair) 8171 pe SMS karein",
    "official portal 8171.bisp.gov.pk",
    "qareebi BISP Tehsil office",
]


def cutoff(province: str = "", disabled: bool = False) -> int:
    c = RULES["pmt_cutoff_by_province"].get((province or "").lower(), RULES["pmt_cutoff"])
    return max(c, RULES["pmt_cutoff_disabled_member"]) if disabled else c


def navigate(pmt: Optional[float], province: str = "", disabled: bool = False, children: bool = False) -> Dict:
    if pmt is None:
        return {"status": "needs_survey", "cutoff": None}
    c = cutoff(province, disabled)
    lo, hi = RULES["taleemi_wazaif_band"]
    if pmt <= c:
        status = "likely_eligible"
    elif children and lo <= pmt <= hi:
        status = "stipend_possible"
    else:
        status = "unlikely"
    return {"status": status, "cutoff": c, "pmt": pmt}


def message(r: Dict, lang: str = "en") -> str:
    t = T[lang]
    lo, hi = RULES["taleemi_wazaif_band"]
    out = []
    if r["status"] == "needs_survey":
        out.append(t["survey"])
    elif r["status"] == "likely_eligible":
        out += [
            t["likely"].format(c=r["cutoff"]),
            t["female"],
            t["amount"].format(a=RULES["quarterly_amount_pkr"], b=RULES["quarterly_amount_from_2027_01_pkr"]),
        ]
    elif r["status"] == "stipend_possible":
        out.append(t["stipend"].format(lo=lo, hi=hi))
    else:
        out += [t["unlikely"].format(s=r["pmt"], c=r["cutoff"]), t["change"]]
    checks = CHECKS_UR if lang == "ur-roman" else RULES["official_checks"]
    out += [t["confirm"].format(c="; ".join(checks)), t["scam"], t["checked"].format(d=RULES["checked_on"])]
    return "\n".join(out)
