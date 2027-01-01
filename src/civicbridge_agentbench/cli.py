import argparse
import json

from .core import assess, evaluate, generate_cases


def main(argv=None):
    parser = argparse.ArgumentParser(prog="civicbridge")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    ev = sub.add_parser("evaluate")
    ev.add_argument("--scenarios", type=int, default=100)
    ev.add_argument("--seed", type=int, default=17)
    b = sub.add_parser("bisp", help="Benazir Kafaalat navigator (published rules, official checks)")
    b.add_argument("--pmt", type=float, help="the household's PMT score, if known")
    b.add_argument("--no-survey", action="store_true", help="the household has never been surveyed")
    b.add_argument("--province", default="")
    b.add_argument("--disabled-member", action="store_true")
    b.add_argument("--school-children", action="store_true")
    b.add_argument("--lang", default="en", choices=["en", "ur-roman"])
    b.add_argument("--sources", action="store_true")
    n = sub.add_parser("navigate", help="which UK, Scottish or Pakistani services a household may qualify for")
    n.add_argument("--text", help="describe the situation in English or Roman Urdu instead of the options below")
    n.add_argument("--audio", help="or a voice recording of the situation (transcribed on this computer)")
    n.add_argument("--nation", choices=["england", "scotland", "wales", "northern_ireland", "pakistan"])
    n.add_argument("--age", type=int)
    n.add_argument("--couple", action="store_true")
    n.add_argument("--savings", type=float)
    n.add_argument("--weekly-income", type=float)
    n.add_argument("--child", type=int, action="append", default=[], help="a child's age (repeat for each child)")
    n.add_argument("--benefit", action="append", default=[], help="a benefit already received, e.g. universal_credit")
    n.add_argument("--disabled", action="store_true")
    n.add_argument("--low-income", action="store_true")
    n.add_argument("--cnic", choices=["yes", "no"])
    n.add_argument("--have", action="append", default=[], help="evidence already ready, e.g. identity, address")
    n.add_argument("--income-on-doc", type=float, action="append", default=[], help="weekly income on a document")
    n.add_argument("--address-on-doc", action="append", default=[], help="address on a document")
    n.add_argument("--lang", default="en", choices=["en", "ur-roman"])
    n.add_argument("--form-guide", help="write what each part of the application form asks, and what to have ready")
    n.add_argument("--checklist", help="write a printable checklist (Markdown) here")
    n.add_argument("--page", help="write a phone page for the household here (large text, reads aloud)")
    n.add_argument("--case-page", help="write a case page for an advice worker here (reasons, evidence, notes)")
    n.add_argument("--log", help="append the outcome to this log (no names or identity numbers)")
    n.add_argument("--json", action="store_true", help="print one JSON line (for ULAK and other programs)")
    st = sub.add_parser("stats", help="how many cases went to each service, and how many to a person")
    st.add_argument("log")
    ak = sub.add_parser("ask", help="one front door: a help question is screened, a service report is routed")
    ak.add_argument("text")
    ak.add_argument("--routing-cmd", help="the service-routing project's command (default: ROUTING_CMD)")
    ak.add_argument("--out", default="routed")
    args = parser.parse_args(argv)
    if args.command == "ask":
        from . import pipeline as PL

        kinds = PL.kind(args.text)
        if "report" in kinds:
            recs = PL.route(args.text, args.routing_cmd, args.out)
            if recs is None:
                print("report: the service-routing project is not set up (ROUTING_CMD); nothing was filed")
            for r in recs or []:
                print(f"report filed: {r['ref']} to {r['department']}{' (URGENT)' if r.get('urgent') else ''}, "
                      f"expected by {r.get('expected_by', '')}")
        if "help" in kinds:
            return main(["navigate", "--text", args.text])
        return 0
    if args.command in ("navigate", "stats"):
        return _navigate(parser, args)
    if args.command == "bisp":
        from .bisp import RULES, message, navigate

        if args.pmt is None and not args.no_survey:
            parser.error("give --pmt, or --no-survey")
        r = navigate(None if args.no_survey else args.pmt, args.province, args.disabled_member, args.school_children)
        print(message(r, args.lang))
        if args.sources:
            print("\nSources:\n" + "\n".join(f"- {s['claim']}: {s['url']}" for s in RULES["sources"]))
        return
    if args.command == "demo":
        case = generate_cases(1, 17)[0]
        print(
            json.dumps(
                {"case": case.__dict__, "assessment": assess(case, "coordinated_safety_gated").to_dict()}, indent=2
            )
        )
    else:
        print(
            json.dumps(
                {"scenarios": args.scenarios, "seed": args.seed, "results": evaluate(args.scenarios, args.seed)},
                indent=2,
            )
        )


def _navigate(parser, a):
    from pathlib import Path

    from . import navigator as nav

    if a.command == "stats":
        print(json.dumps(nav.stats(Path(a.log)), indent=2))
        return 0
    if a.audio and not a.text:
        from .voice import transcribe

        a.text = transcribe(a.audio)
        print(f"heard: {a.text}")
    facts = nav.parse_text(a.text) if a.text else {}
    for key, val in (("nation", a.nation), ("age", a.age), ("savings", a.savings), ("weekly_income", a.weekly_income)):
        if val is not None:
            facts[key] = val
    if a.json and ("nation" not in facts or "age" not in facts):
        ask = [q for k, q in (("nation", "Which country or area do you live in?"), ("age", "How old are you?"))
               if k not in facts]
        print(json.dumps({"complete": False, "ask": ask, "facts": facts}))
        return 3
    if "nation" not in facts or "age" not in facts:
        parser.error("say where the household lives and the age (--nation, --age, or in --text)")
    person = nav.Person(
        nation=facts["nation"],
        age=facts["age"],
        couple=a.couple or bool(facts.get("couple")),
        savings=facts.get("savings", 0.0),
        weekly_income=facts.get("weekly_income"),
        children_ages=a.child or facts.get("children_ages", []),
        benefits=a.benefit or facts.get("benefits", []),
        disabled=a.disabled or bool(facts.get("disabled")),
        low_income=True if a.low_income else facts.get("low_income"),
        has_cnic={"yes": True, "no": False}.get(a.cnic, facts.get("has_cnic")),
        evidence=a.have,
        reported_incomes=a.income_on_doc,
        reported_addresses=a.address_on_doc,
    )
    res = nav.screen(person)
    if a.json:
        print(json.dumps({"complete": True, "facts": facts, "results": res["results"], "conflicts": res["conflicts"],
                          "checked_on": res["checked_on"]}, default=str))
        return 0
    for r in res["results"]:
        value = f", about £{r['estimate_gbp_year']:,.0f} a year" if r["estimate_gbp_year"] else ""
        print(f"{r['name']}: {r['status']}{value}")
        for why in r["reasons"]:
            print(f"   - {why}")
    for c in res["conflicts"]:
        print("FOR A PERSON TO CHECK:", c)
    print(f"\nRules checked on {res['checked_on']}. This is a screening, never a refusal; an adviser decides.")
    if a.form_guide:
        Path(a.form_guide).write_text(nav.form_guide(res, a.lang), encoding="utf-8")
        print(f"form guide written to {a.form_guide}")
    if a.checklist:
        Path(a.checklist).write_text(nav.checklist(person, res, a.lang), encoding="utf-8")
        print(f"checklist written to {a.checklist}")
    if a.page or a.case_page:
        from . import pages
        if a.page:
            Path(a.page).write_text(pages.household_page(person, res, a.lang), encoding="utf-8")
            print(f"household page written to {a.page}")
        if a.case_page:
            Path(a.case_page).write_text(pages.case_page(person, res), encoding="utf-8")
            print(f"case page written to {a.case_page}")
    if a.log:
        nav.log_case(Path(a.log), person, res)
    return 0


if __name__ == "__main__":
    main()
