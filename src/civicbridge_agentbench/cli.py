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
    args = parser.parse_args()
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
