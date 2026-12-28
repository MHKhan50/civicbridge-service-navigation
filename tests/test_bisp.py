from civicbridge_agentbench.bisp import RULES, cutoff, message, navigate


def test_cutoffs_follow_the_published_rules():
    assert cutoff() == 32 and cutoff(disabled=True) == 37 and cutoff("Balochistan") == 60
    assert cutoff("balochistan", disabled=True) == 60


def test_status_bands():
    assert navigate(30)["status"] == "likely_eligible"
    assert navigate(32)["status"] == "likely_eligible"
    assert navigate(35)["status"] == "unlikely"
    assert navigate(35, disabled=True)["status"] == "likely_eligible"
    assert navigate(38, children=True)["status"] == "stipend_possible"
    assert navigate(45, children=True)["status"] == "unlikely"
    assert navigate(None)["status"] == "needs_survey"


def test_never_decides_and_always_warns_about_scams():
    for r in (navigate(10), navigate(50), navigate(None), navigate(38, children=True)):
        for lang in ("en", "ur-roman"):
            m = message(r, lang)
            assert "8171" in m and ("Nobody may charge" in m or "koi paise nahi le sakta" in m)
            assert "you are eligible" not in m.lower() and "approved" not in m.lower()


def test_no_score_is_guessed_without_a_survey():
    m = message(navigate(None))
    assert "NSER" in m and "likely eligible" not in m


def test_every_number_has_a_source():
    assert RULES["checked_on"] and len(RULES["sources"]) >= 4
    assert all(s["url"].startswith("https://") for s in RULES["sources"])


def test_roman_urdu_amounts():
    m = message(navigate(20), "ur-roman")
    assert "Rs 14,500 har teen mahine" in m and "Rs 18,000" in m
