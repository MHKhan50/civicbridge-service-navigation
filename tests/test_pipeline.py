import sys

from civicbridge_agentbench import cli
from civicbridge_agentbench import navigator as nav
from civicbridge_agentbench import pipeline as PL


def test_kind_sorts_help_and_reports():
    assert PL.kind("street light broken outside my house") == ["report"]
    assert PL.kind("can I get Universal Credit, I live in Glasgow") == ["help"]
    assert PL.kind("bins missed again and I need help with council tax") == ["report", "help"]


def test_ask_routes_reports_and_screens_questions(tmp_path, capsys):
    fake = tmp_path / "route.py"
    fake.write_text("import json;print(json.dumps([{'ref':'SR-9','department':'waste','urgent':False,"
                    "'expected_by':'2027-01-08'}]))")
    cli.main(["ask", "bins missed again, I live in Glasgow, age 70, low income, can I get pension credit",
              "--routing-cmd", f"{sys.executable} {fake}", "--out", str(tmp_path)])
    out = capsys.readouterr().out
    assert "report filed: SR-9 to waste" in out and "Pension Credit" in out


def test_form_guide_lists_parts_for_likely_programmes():
    res = nav.screen(nav.Person(nation="scotland", age=34, children_ages=[3], low_income=True,
                                benefits=["universal_credit"]))
    g = nav.form_guide(res)
    assert "Getting ready for the form" in g and "| Bank account |" in g and "mygov.scot" in g
