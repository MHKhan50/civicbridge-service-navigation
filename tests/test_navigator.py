import json

from civicbridge_agentbench import navigator as nav
from civicbridge_agentbench.cli import main


def test_scottish_family_gets_child_payment_first():
    p = nav.Person("scotland", 34, couple=True, savings=2000, children_ages=[3, 9], benefits=["universal_credit"])
    res = nav.screen(p)["results"]
    assert res[0]["programme"] == "scottish_child_payment" and res[0]["status"] == "likely"
    assert res[0]["estimate_gbp_year"] == round(28.20 * 52 * 2)
    assert {r["programme"] for r in res} >= {"universal_credit", "council_tax_reduction", "scotland_free_bus"}


def test_never_refuses_only_flags_for_a_person():
    p = nav.Person("england", 40, savings=50000)
    uc = next(r for r in nav.screen(p)["results"] if r["programme"] == "universal_credit")
    assert uc["status"] == "unlikely, a person should confirm" and uc["person_review"]
    assert all(
        r["status"] in ("likely", "maybe", "unlikely, a person should confirm") for r in nav.screen(p)["results"]
    )


def test_pension_credit_income_and_estimate():
    p = nav.Person("wales", 70, weekly_income=200.0)
    pc = next(r for r in nav.screen(p)["results"] if r["programme"] == "pension_credit")
    assert pc["status"] == "likely" and pc["estimate_gbp_year"] == round((227.10 - 200) * 52)
    high = nav.Person("wales", 70, weekly_income=400.0)
    pc2 = next(r for r in nav.screen(high)["results"] if r["programme"] == "pension_credit")
    assert pc2["status"] == "maybe" and any("may still qualify" in x for x in pc2["reasons"])


def test_conflicting_documents_go_to_a_person():
    p = nav.Person("england", 30, reported_incomes=[200, 260], reported_addresses=["1 High St", "9 Low Rd"])
    res = nav.screen(p)
    assert len(res["conflicts"]) == 2 and all(r["person_review"] for r in res["results"])


def test_pakistan_needs_cnic_first():
    res = nav.screen(nav.Person("pakistan", 40, has_cnic=False, low_income=True))["results"]
    assert res[0]["programme"] == "nadra_cnic"
    bisp = next(r for r in res if r["programme"] == "bisp")
    assert bisp["status"].startswith("unlikely")


def test_parse_roman_urdu_and_english():
    f = nav.parse_text("Faisalabad, umar 40, 2 bachay 5 saal aur 8 saal, cnic nahi, ghareeb")
    assert f["nation"] == "pakistan" and f["age"] == 40 and f["children_ages"] == [5, 8]
    assert f["has_cnic"] is False and f["low_income"] is True
    g = nav.parse_text("I live in Glasgow, aged 70, with my wife, £300 a week, savings £5,000")
    assert g == {"nation": "scotland", "age": 70, "couple": True, "weekly_income": 300.0, "savings": 5000.0}


def test_checklist_log_and_stats(tmp_path):
    p = nav.Person("scotland", 34, children_ages=[2], benefits=["universal_credit"], evidence=["identity"])
    res = nav.screen(p)
    md = nav.checklist(p, res, "ur-roman")
    assert md.startswith("# Kaagzat ki checklist") and "- [ ] the child's date of birth" in md
    log = tmp_path / "log.jsonl"
    nav.log_case(log, p, res)
    nav.log_case(log, nav.Person("england", 80), nav.screen(nav.Person("england", 80)))
    text = log.read_text()
    assert "34" not in json.loads(text.splitlines()[0])["facts_hash"]
    s = nav.stats(log)
    assert s["cases"] == 2 and s["programmes"]["universal_credit"]["unlikely"] == 1


def test_cli(tmp_path, capsys):
    out = tmp_path / "c.md"
    log = tmp_path / "l.jsonl"
    assert (
        main(
            [
                "navigate",
                "--text",
                "Glasgow, umar 34, 1 bacha 4 saal, universal credit",
                "--checklist",
                str(out),
                "--log",
                str(log),
            ]
        )
        == 0
    )
    assert "Scottish Child Payment: likely" in capsys.readouterr().out and out.exists()
    assert main(["stats", str(log)]) == 0


def test_roman_urdu_low_income_word_order():
    from civicbridge_agentbench.navigator import parse_text

    for t in ("aamdani kam hai", "kam aamdani hai", "amdani kam"):
        assert parse_text("Pakistan " + t).get("low_income") is True
