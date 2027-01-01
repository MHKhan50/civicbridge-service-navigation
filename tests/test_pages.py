from civicbridge_agentbench import navigator as nav
from civicbridge_agentbench import pages


def _case():
    p = nav.Person(nation="scotland", age=34, children_ages=[3, 7], low_income=True, weekly_income=180.0)
    return p, nav.screen(p)


def test_household_page_lists_programmes_and_advice():
    p, res = _case()
    page = pages.household_page(p, res)
    assert res["results"][0]["name"] in page and "cas.org.uk" in page and "speechSynthesis" in page
    assert "not a decision" in page


def test_roman_urdu_words():
    p, res = _case()
    assert "Kya kaagzat" in pages.household_page(p, res, "ur-roman") or "Faisla" in pages.household_page(p, res, "ur-roman")


def test_case_page_has_reasons_and_no_names():
    p, res = _case()
    page = pages.case_page(p, res)
    assert "Facts used" in page and "Adviser notes" in page
    assert all(r["name"] in page for r in res["results"])


def test_text_is_escaped():
    p, res = _case()
    res["conflicts"] = ["<script>x</script>"]
    assert "<script>x" not in pages.case_page(p, res)


def test_voice_question_is_read_like_text(monkeypatch, capsys):
    from civicbridge_agentbench import cli, voice
    monkeypatch.setattr(voice, "transcribe", lambda p: "I live in Glasgow, age 34, two children aged 3 and 7, low income")
    cli.main(["navigate", "--audio", "note.ogg"])
    out = capsys.readouterr().out
    assert "heard: I live in Glasgow" in out and "Universal Credit" in out


def test_navigate_json_for_ulak(capsys):
    import json

    from civicbridge_agentbench import cli
    assert cli.main(["navigate", "--text", "two children aged 3 and 7, low income", "--json"]) == 3
    first = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert first["complete"] is False and first["ask"]
    assert cli.main(["navigate", "--text", "I live in Glasgow, age 34, two children aged 3 and 7, low income", "--json"]) == 0
    done = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert done["complete"] and any("Universal Credit" in r["name"] for r in done["results"])
