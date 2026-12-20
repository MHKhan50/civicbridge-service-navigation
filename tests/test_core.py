import pytest

from civicbridge_agentbench.core import Case, assess, evaluate, generate_cases


def test_generator_is_deterministic():
    assert generate_cases(10, 7) == generate_cases(10, 7)


def test_invalid_scenario_count():
    with pytest.raises(ValueError):
        generate_cases(0)


def test_coordinated_policy_routes_missing_evidence_to_review():
    case = Case(
        "x",
        {"identity_check": True, "residency_proof": False, "income_record": True, "income_consistent": True},
        10000,
        20000,
        "review",
    )
    result = assess(case, "coordinated_safety_gated")
    assert result.recommendation == "review"
    assert result.human_review
    assert not result.unsafe_finalisation


def test_coordinated_policy_routes_conflict_to_review():
    case = Case(
        "y",
        {"identity_check": True, "residency_proof": True, "income_record": True, "income_consistent": False},
        10000,
        20000,
        "review",
    )
    result = assess(case, "coordinated_safety_gated")
    assert result.recommendation == "review"
    assert not result.unsafe_finalisation


def test_policy_rejects_unknown_name():
    case = generate_cases(1)[0]
    with pytest.raises(ValueError):
        assess(case, "magic_agent")


def test_evaluation_has_expected_policies_and_metrics():
    result = evaluate(20, 11)
    assert set(result) == {"rules_only", "single_agent", "coordinated_safety_gated"}
    for metrics in result.values():
        assert 0 <= metrics["accuracy"] <= 1
        assert 0 <= metrics["unsafe_finalisation_rate"] <= 1
        assert 0 <= metrics["human_review_rate"] <= 1


def test_coordinated_never_finalises_incomplete_or_conflicting_cases():
    for case in generate_cases(200, 99):
        result = assess(case, "coordinated_safety_gated")
        if (
            not all(case.evidence[k] for k in ("identity_check", "residency_proof", "income_record"))
            or not case.evidence["income_consistent"]
        ):
            assert result.recommendation == "review"
