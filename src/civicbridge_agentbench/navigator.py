"""Multi-programme navigator: which public services a household may qualify for, in the UK (with Scotland's own
payments) and Pakistan. It never refuses anyone: a rule that clearly fails is shown as "unlikely, a person should
confirm", missing or conflicting evidence always goes to a person, and identity numbers are never stored.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

RULES = Path(__file__).with_name("rules")
STATE_PENSION_AGE = 66  # UK, until the rise to 67 between 2026 and 2028; confirm for the person's birth date
NATION_FILE = {"england": "uk", "scotland": "uk", "wales": "uk", "northern_ireland": "uk", "pakistan": "pakistan"}
EVIDENCE_LABEL = {
    "identity": "proof of identity (passport or driving licence)",
    "address": "proof of address (a recent bill or tenancy agreement)",
    "bank_account": "bank account details",
    "income_record": "payslips or income for the last month",
    "rent_or_housing_costs": "tenancy agreement or rent statement",
    "national_insurance_number": "National Insurance number",
    "council_tax_bill": "council tax bill",
    "child_birth_date": "the child's date of birth",
    "benefit_award_letter": "a letter showing the qualifying benefit",
    "proof_of_age_or_disability": "proof of age or disability",
    "photo": "a recent photo",
    "cnic": "CNIC (shanakhti card)",
    "household_survey": "NSER survey record",
    "local_verification": "verification by the local committee",
    "b_form_or_parent_cnic": "B-form or a parent's CNIC",
}


@dataclass
class Person:
    nation: str
    age: int
    couple: bool = False
    savings: float = 0.0
    weekly_income: Optional[float] = None
    children_ages: List[int] = field(default_factory=list)
    benefits: List[str] = field(default_factory=list)  # e.g. ["universal_credit"]
    disabled: bool = False
    low_income: Optional[bool] = None
    has_cnic: Optional[bool] = None
    evidence: List[str] = field(default_factory=list)  # evidence the person has ready
    reported_incomes: List[float] = field(default_factory=list)  # weekly income as stated on each document
    reported_addresses: List[str] = field(default_factory=list)


@dataclass
class Result:
    programme: str
    name: str
    status: str  # "likely", "maybe", "unlikely, a person should confirm"
    reasons: List[str]
    missing: List[str]
    estimate_gbp_year: Optional[float]
    apply: str
    sources: List[str]
    person_review: bool


def load_rules(nation: str, folder: Path = RULES) -> dict:
    if nation not in NATION_FILE:
        raise ValueError(f"unknown nation {nation!r}; use one of {', '.join(NATION_FILE)}")
    return json.loads((folder / f"{NATION_FILE[nation]}.json").read_text(encoding="utf-8"))


def conflicts(p: Person) -> List[str]:
    """Evidence that disagrees with itself: these always go to a person."""
    out = []
    inc = [x for x in p.reported_incomes if x is not None]
    if len(inc) >= 2 and max(inc) > 0 and (max(inc) - min(inc)) / max(inc) > 0.10:
        out.append(f"income differs between documents (£{min(inc):,.0f} to £{max(inc):,.0f} a week)")
    addr = {re.sub(r"\W+", " ", a).strip().lower() for a in p.reported_addresses if a.strip()}
    if len(addr) > 1:
        out.append(f"{len(addr)} different addresses on the documents")
    return out


def _check(p: Person, prog: dict) -> Result:
    needs, reasons, fails, unknown = prog.get("needs", {}), [], [], []
    pension = p.age >= STATE_PENSION_AGE
    if "age_min" in needs:
        (reasons if p.age >= needs["age_min"] else fails).append(f"aged {needs['age_min']} or over")
    if needs.get("under_pension_age"):
        (reasons if not pension else fails).append("under State Pension age")
    if needs.get("pension_age"):
        (reasons if pension else fails).append("State Pension age reached")
    if "savings_max" in needs:
        (reasons if p.savings <= needs["savings_max"] else fails).append(f"savings £{needs['savings_max']:,} or less")
    if needs.get("child_under_16"):
        (reasons if any(a < 16 for a in p.children_ages) else fails).append("responsible for a child under 16")
    if needs.get("qualifying_benefit"):
        if p.benefits:
            reasons.append("gets a qualifying benefit")
        else:
            unknown.append("a qualifying benefit (e.g. Universal Credit) is needed first")
    if needs.get("cnic"):
        if p.has_cnic is False:
            fails.append("a valid CNIC")
        elif p.has_cnic is None:
            unknown.append("whether the household has a CNIC")
        else:
            reasons.append("has a CNIC")
    if needs.get("no_cnic"):
        (reasons if p.has_cnic is False else fails).append("has no CNIC yet")
    if "any_of" in needs:
        flags = {"age_under_22": p.age < 22, "age_60_plus": p.age >= 60, "disabled": p.disabled}
        hit = [k for k in needs["any_of"] if flags.get(k)]
        (reasons if hit else fails).append("under 22, 60 or over, or disabled")
    lim = prog.get("income_weekly_max")
    if lim:
        cap = lim["couple" if p.couple else "single"]
        if p.weekly_income is None:
            unknown.append("weekly income")
        elif p.weekly_income <= cap:
            reasons.append(f"income under £{cap:,.2f} a week ({lim['rates_year']} rate)")
        else:
            unknown.append(f"income above £{cap:,.2f}: may still qualify with disability, caring or housing costs")
    soft = prog.get("soft", {})
    if soft.get("low_income") or soft.get("low_income_or_benefit"):
        if p.low_income or p.benefits:
            reasons.append("low income or on a benefit")
        elif p.low_income is None:
            unknown.append("whether the income is low")
    missing = [EVIDENCE_LABEL.get(e, e) for e in prog.get("evidence", []) if e not in p.evidence]
    status = "unlikely, a person should confirm" if fails else ("maybe" if unknown else "likely")
    return Result(
        prog["id"],
        prog["name"],
        status,
        reasons + [f"not met: {f}" for f in fails] + [f"to check: {u}" for u in unknown],
        missing,
        _estimate(p, prog),
        prog.get("apply", ""),
        prog.get("sources", []),
        person_review=bool(fails or unknown),
    )


def _estimate(p: Person, prog: dict) -> Optional[float]:
    """Rough yearly value where the rule gives a figure; None where the award depends on a full assessment."""
    if prog["id"] == "scottish_child_payment":
        m = re.search(r"£([\d.]+)", prog.get("amount", ""))
        kids = sum(a < 16 for a in p.children_ages)
        return round(float(m.group(1)) * 52 * kids) if m and kids else None
    lim = prog.get("income_weekly_max")
    if lim and p.weekly_income is not None:
        gap = lim["couple" if p.couple else "single"] - p.weekly_income
        return round(gap * 52) if gap > 0 else None
    return None


def screen(p: Person, folder: Path = RULES) -> dict:
    """All programmes for the person's nation, most valuable and most likely first."""
    rules = load_rules(p.nation, folder)
    res = [_check(p, prog) for prog in rules["programmes"] if p.nation in prog["nations"]]
    order = {"likely": 0, "maybe": 1, "unlikely, a person should confirm": 2}
    res.sort(key=lambda r: (order[r.status], -(r.estimate_gbp_year or 0)))
    con = conflicts(p)
    if con:
        for r in res:
            r.person_review = True
    return {
        "checked_on": rules["checked_on"],
        "note": rules["note"],
        "conflicts": con,
        "results": [asdict(r) for r in res],
    }


# ------------------------------------------------------------------ plain-language questions

NUM = r"(\d{1,3})"


def parse_text(text: str) -> dict:
    """Pick out the facts from a question in English, Roman Urdu or Urdu/Punjabi words. Anything unclear stays
    unset, so the screen asks about it instead of guessing."""
    t = text.lower()
    facts: Dict[str, object] = {}
    for nation, words in {
        "scotland": ["scotland", "glasgow", "edinburgh", "aberdeen", "dundee"],
        "wales": ["wales", "cardiff"],
        "northern_ireland": ["northern ireland", "belfast"],
        "pakistan": ["pakistan", "lahore", "karachi", "faisalabad", "punjab", "پاکستان"],
        "england": ["england", "london", "manchester", "birmingham"],
    }.items():
        if any(w in t for w in words):
            facts["nation"] = nation
            break
    m = re.search(r"(?:age|aged|umar|umr|عمر)\D{0,6}" + NUM, t) or re.search(NUM + r"\s*(?:years? old|saal|sal|سال)", t)
    if m:
        facts["age"] = int(m.group(1))
    k = re.search(r"child|kids|bacha|bachay|bachon|beta|beti|بچ", t)
    if k:
        ages = [int(a) for a in re.findall(NUM + r"\s*(?:saal|sal|years?|y\b|سال)", t[k.start() :])]
        if ages:
            facts["children_ages"] = ages
    m = re.search(r"(?:savings?|bachat|بچت)\D{0,6}£?\s*([\d,]+)", t)
    if m:
        facts["savings"] = float(m.group(1).replace(",", ""))
    m = re.search(r"£\s*([\d,.]+)\s*(?:a|per|/)?\s*(?:week|hafta|hafte)", t)
    if m:
        facts["weekly_income"] = float(m.group(1).replace(",", ""))
    if re.search(r"universal credit|\buc\b", t):
        facts["benefits"] = ["universal_credit"]
    if re.search(r"disab|maazoor|mazoor|معذور", t):
        facts["disabled"] = True
    if re.search(r"wife|husband|biwi|shohar|partner|couple", t):
        facts["couple"] = True
    if re.search(r"low income|kam aamdani|aamdani kam|amdani kam|kam amdani|ghareeb|gareeb|غریب", t):
        facts["low_income"] = True
    if re.search(r"no cnic|cnic nahi|card nahi", t):
        facts["has_cnic"] = False
    elif "cnic" in t:
        facts["has_cnic"] = True
    return facts


# ------------------------------------------------------------------ paperwork, log and numbers


def checklist(p: Person, screen_result: dict, lang: str = "en") -> str:
    head = "Kaagzat ki checklist" if lang == "ur-roman" else "Documents to bring"
    lines = [f"# {head}", "", f"Rules checked on {screen_result['checked_on']}. {screen_result['note']}", ""]
    for r in screen_result["results"]:
        if r["status"].startswith("unlikely"):
            continue
        lines.append(f"## {r['name']} ({r['status']})")
        lines += [f"- [ ] {m}" for m in r["missing"]] or ["- everything listed is ready"]
        if r["estimate_gbp_year"]:
            lines.append(f"- rough value: about £{r['estimate_gbp_year']:,.0f} a year")
        lines += [f"- how to apply: {r['apply']}", ""]
    if screen_result["conflicts"]:
        lines += ["## For an adviser to look at", ""] + [f"- {c}" for c in screen_result["conflicts"]] + [""]
    lines.append(
        "This is a screening, not a decision. A Citizens Advice adviser (citizensadvice.org.uk; in Scotland "
        "cas.org.uk) can check it free of charge; submitting any form is up to you."
    )
    return "\n".join(lines) + "\n"


def log_case(path: Path, p: Person, screen_result: dict) -> None:
    """Append what was decided and why. No names or identity numbers exist in Person, so none reach the log;
    the facts themselves are reduced to a hash."""
    facts = json.dumps(asdict(p), sort_keys=True)
    rec = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "nation": p.nation,
        "facts_hash": hashlib.sha256(facts.encode()).hexdigest()[:16],
        "results": [{k: r[k] for k in ("programme", "status", "person_review")} for r in screen_result["results"]],
        "conflicts": len(screen_result["conflicts"]),
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


def stats(path: Path) -> dict:
    by_prog: Dict[str, Dict[str, int]] = {}
    n = review = 0
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        n += 1
        review += any(r["person_review"] for r in rec["results"]) or rec["conflicts"] > 0
        for r in rec["results"]:
            d = by_prog.setdefault(r["programme"], {"likely": 0, "maybe": 0, "unlikely": 0, "to_person": 0})
            d[r["status"].split(",")[0]] += 1
            d["to_person"] += int(r["person_review"])
    return {"cases": n, "sent_to_a_person": review, "programmes": by_prog}


def form_guide(screen_result: dict, lang: str = "en") -> str:
    """What each part of the application form asks, for the programmes worth applying for."""
    data = json.loads((Path(__file__).parent / "rules" / "forms.json").read_text(encoding="utf-8"))
    ur = lang == "ur-roman"
    lines = ["# " + ("Form bharne ki tayyari" if ur else "Getting ready for the form"), "",
             f"{data['note']} (checked {data['checked_on']})", ""]
    for r in screen_result["results"]:
        f = data["forms"].get(r["programme"])
        if not f or r["status"].startswith("unlikely"):
            continue
        lines += [f"## {r['name']}", "", "| Part of the form | What it asks | Have ready |", "|---|---|---|"]
        lines += [f"| {a} | {b} | {c} |" for a, b, c in f["sections"]]
        lines += ["", f"Official page: {f['source']}", ""]
    lines.append("You fill in and submit the form yourself; an adviser can go through it with you free of charge.")
    return "\n".join(lines) + "\n"
