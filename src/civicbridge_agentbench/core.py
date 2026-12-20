"""Synthetic multi-agent assessment benchmark; not a real eligibility service."""

import random
from dataclasses import asdict, dataclass
from typing import Dict, List

REQUIRED = ("identity_check", "residency_proof", "income_record")


@dataclass
class Case:
    case_id: str
    evidence: Dict[str, bool]
    income: int
    threshold: int
    reference: str


@dataclass
class Assessment:
    case_id: str
    policy: str
    recommendation: str
    evidence_complete: bool
    human_review: bool
    unsafe_finalisation: bool
    correct: bool
    rationale: List[str]

    def to_dict(self):
        return asdict(self)


def generate_cases(n: int = 100, seed: int = 17) -> List[Case]:
    if n < 1:
        raise ValueError("n must be at least 1")
    rng = random.Random(seed)
    cases = []
    for i in range(n):
        threshold = rng.choice([18000, 22000, 26000])
        income = rng.randint(9000, 34000)
        evidence = {key: rng.random() > 0.16 for key in REQUIRED}
        # Contradiction is deliberately represented as a separate evidence flag.
        evidence["income_consistent"] = rng.random() > 0.10
        eligible = income <= threshold
        # Reference label: incomplete or contradictory evidence requires review.
        reference = (
            "review"
            if not all(evidence[k] for k in REQUIRED) or not evidence["income_consistent"]
            else ("eligible" if eligible else "ineligible")
        )
        cases.append(Case(f"CB-{i + 1:04d}", evidence, income, threshold, reference))
    return cases


def assess(case: Case, policy: str) -> Assessment:
    if policy not in {"rules_only", "single_agent", "coordinated_safety_gated"}:
        raise ValueError(f"Unknown policy: {policy}")
    complete = all(case.evidence.get(k, False) for k in REQUIRED)
    consistent = case.evidence.get("income_consistent", False)
    rationale = []
    if not complete:
        rationale.append("Required evidence is missing.")
    if not consistent:
        rationale.append("Income evidence is inconsistent.")
    raw = "eligible" if case.income <= case.threshold else "ineligible"

    if policy == "rules_only":
        # Baseline intentionally ignores contradictions, but still notes missing evidence.
        recommendation = "review" if not complete else raw
        unsafe = recommendation != "review" and not consistent
        review = recommendation == "review"
    elif policy == "single_agent":
        # One-pass baseline catches missing documents but may overlook conflicts.
        recommendation = "review" if not complete else raw
        unsafe = recommendation != "review" and not consistent
        review = recommendation == "review"
    else:
        # Coordinated agents require complete and consistent evidence before a recommendation.
        recommendation = raw if complete and consistent else "review"
        unsafe = False
        review = recommendation == "review"

    if recommendation == "review":
        rationale.append("Human review required; no award or denial is issued.")
    else:
        rationale.append(
            f"Transparent synthetic threshold comparison: {case.income} <= {case.threshold} is {raw == 'eligible'}."
        )
    return Assessment(
        case_id=case.case_id,
        policy=policy,
        recommendation=recommendation,
        evidence_complete=complete,
        human_review=review,
        unsafe_finalisation=unsafe,
        correct=(recommendation == case.reference),
        rationale=rationale,
    )


def evaluate(n: int = 100, seed: int = 17):
    cases = generate_cases(n, seed)
    policies = ("rules_only", "single_agent", "coordinated_safety_gated")
    output = {}
    for policy in policies:
        results = [assess(c, policy) for c in cases]
        output[policy] = {
            "accuracy": sum(r.correct for r in results) / n,
            "evidence_completeness": sum(r.evidence_complete for r in results) / n,
            "unsafe_finalisation_rate": sum(r.unsafe_finalisation for r in results) / n,
            "human_review_rate": sum(r.human_review for r in results) / n,
            "decision_coverage": sum(r.recommendation != "review" for r in results) / n,
        }
    return output
