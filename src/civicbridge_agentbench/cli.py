import argparse
import json

from .core import assess, evaluate, generate_cases


def main():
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
    args = parser.parse_args()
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


if __name__ == "__main__":
    main()
