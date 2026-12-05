# CivicBridge: Public-Service Navigation

**Can a workflow of small, checkable steps help people find which public services they may be eligible for, while
never denying anyone automatically and always sending missing or conflicting evidence to a person?**

Version `0.1.0` (prototype) · Python 3.9+ · standard library only · synthetic cases

## Design
| Step | Role |
|---|---|
| IntakeAgent | checks required fields and evidence references |
| EvidenceAgent | checks that evidence is present and consistent |
| EligibilityAgent | applies transparent rules (synthetic programmes) |
| SafetyAgent | blocks any final decision that is not supported by evidence |
| CoordinatorAgent | assembles an auditable result |

Rules:
- The output is a **review recommendation**, never an award or a denial.
- No protected attributes are used.
- Synthetic cases only.

7 tests check that the scenarios can be regenerated, that missing or conflicting evidence goes to human review,
that incomplete or conflicting cases are never finalised, and that the evaluation reports every policy and metric.

## Next (v0.2)
- Replace the synthetic programmes with rules transcribed from public eligibility guidance, for example GOV.UK
  pages. Record each rule's source and date.
- Build a test set of hand-written cases with known correct outcomes.
- Compare rule-based, single-agent and multi-agent versions on correctness, how often they ask for a human, and audit
  completeness.

## Run
```bash
pip install -e ".[dev]" && pytest -q
```
See `docs/RESEARCH_PROTOCOL.md` and `REFERENCES.md`.

## Licence and citation
MIT. See `CITATION.cff`.
