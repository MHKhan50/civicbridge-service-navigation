# CivicBridge: Public-Service Navigation

[![CI](https://github.com/MHKhan50/civicbridge-service-navigation/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/civicbridge-service-navigation/actions/workflows/ci.yml)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25134619.svg)](https://doi.org/10.5281/zenodo.25134619)

**Can a workflow of small, checkable steps help people find which public services they may be eligible for, while
never denying anyone automatically and always sending missing or conflicting evidence to a person?**

Version `0.1.0` (prototype) · Python 3.9+ · standard library only · synthetic cases, plus a real-data study on CLINC150

**Main finding (real data):** Every extra point of automation lets more out-of-scope requests through.

## Easy start (no terminal needed)

1. Download this repository (green **Code** button → **Download ZIP**) and unzip it, or clone it.
2. On a Mac, double-click **`start.command`** (the first time, right-click → Open, because it was downloaded).
   On Windows or Linux, run `python -m civicbridge_agentbench.ui` after `pip install -e .`.
3. A page opens in your browser. Pick the task, choose your files, press **Run**. The result and every file it
   writes appear on the page, with download links.

The page runs only on your computer and needs the private link printed in the window; nothing is uploaded anywhere.
It is built from the command line, so it always offers exactly what the tool can do.

## Use it: Benazir Kafaalat navigator (real rules)

```bash
pip install -e .
civicbridge bisp --pmt 30 --lang ur-roman
civicbridge bisp --pmt 35 --disabled-member
civicbridge bisp --pmt 38 --school-children
civicbridge bisp --no-survey --sources
```

The first real programme. Its rules are transcribed into `src/civicbridge_agentbench/rules/bisp.json` with a source
for every number and the date they were checked (28 December 2026): PMT cut-off 32, 37 with a disabled household
member, 60 in Balochistan (government press release), the 33-40 band in which school children may still get the
Taleemi Wazaif stipend (secondary source, marked to confirm), and the quarterly amount.

The navigator keeps the design rules above. It says what the published rules suggest, never that a household
"is eligible". Every answer names the three official checks (SMS the CNIC to 8171, the 8171 portal, the Tehsil
office) and warns that nobody may charge money for registration or a survey. Without an NSER survey, it does not
guess a score; it sends the household to the survey. Messages are in English or Roman Urdu.

Limits: published thresholds only. The PMT formula itself is not public, so the tool cannot estimate a score from
household details, and thresholds change by board decision; re-check the sources before use.

## Use it: which services a household may qualify for

```bash
civicbridge navigate --nation scotland --age 34 --couple --child 3 --child 9 --benefit universal_credit \
    --have identity --checklist checklist.md --log cases.jsonl
civicbridge navigate --text "Faisalabad, umar 40, 2 bachay 5 saal aur 8 saal, cnic nahi" --lang ur-roman
civicbridge stats cases.jsonl
```

The navigator screens one household against UK programmes (Universal Credit, Pension Credit, Council Tax
Reduction), Scotland's own (Scottish Child Payment, free bus travel) and Pakistan's (BISP, Sehat Card, zakat, and a
CNIC from NADRA first). Results come most likely and most valuable first, with a rough yearly value where the rule
gives a figure, the evidence still to gather and how to apply.

It never refuses anyone. A rule that clearly fails shows as "unlikely, a person should confirm". Missing facts, and
documents that disagree with each other (incomes more than 10% apart, different addresses), always send the case to
a person. The tool keeps no names or identity numbers, and the log stores only a hash of the facts. The rules live
in `rules/uk.json` and `rules/pakistan.json`, each dated and linked to its sources; amounts change every April, so
check them before relying on a figure. Situations can also be described in English or Roman Urdu with `--text`.

## Real-data study: routing requests, and handing out-of-scope ones to a person

`oos_study/oos_study.py` uses CLINC150 (Larson et al., EMNLP 2019; CC BY 3.0), "plus" version: 150 everyday service
intents in 10 domains plus requests that fit none of them (18% of the 5,500 test requests). A router
should send in-scope requests to the right intent and hand the rest to a person rather than guess. Two routers
(TF-IDF + logistic regression): one trained on the 150 intents only, one trained with "out of scope" as an extra
class. Each hands off when its confidence is below a threshold chosen on the validation split for a target share
of in-scope requests routed automatically.

| Target routed | Closed router: routed | accuracy | out-of-scope let through | With out-of-scope class: routed | accuracy | out-of-scope let through |
|---|---|---|---|---|---|---|
| 80% | 81% | 97.4% | 9% | 81% | 97.1% | 8% |
| 90% | 91% | 95.0% | 23% | 91% | 94.8% | 19% |
| 95% | 95% | 93.5% | 41% | 95% | 93.0% | 35% |
| 99% | 99% | 91.8% | 80% | 99% | 91.3% | 62% |

![Routing](oos_study/results/oos_routing.png)

Findings:

1. **Every extra point of automation lets more out-of-scope requests through.** Routing 81% of in-scope requests
   lets 9% of out-of-scope ones through; routing 95% lets 41% through; routing 99% lets 80% through.
2. **Training with examples of out-of-scope requests helps, but less than one might hope**: 35% instead of
   41% at 95% routed, and 62% instead of 80% near full automation. Without any threshold the closed router
   sends every out-of-scope request somewhere (100%).
3. **The cost of a safe hand-off rate is human work.** Keeping out-of-scope leaks under about 10% means handing
   about 19% of in-scope requests to a person. For public services this trade-off should be set
   deliberately and published, not left to a default threshold.

Limits: one classical classifier; English only; CLINC150's out-of-scope requests are not public-service requests.
Kaggle CPU notebook: `notebooks/clinc_oos_cpu.ipynb`.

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

The original 7 tests check that the scenarios can be regenerated, that missing or conflicting evidence goes to human review,
that incomplete or conflicting cases are never finalised, and that the evaluation reports every policy and metric.

## Run
```bash
pip install -e ".[dev]" && pytest -q
```
See `docs/RESEARCH_PROTOCOL.md` and `REFERENCES.md`.

## Limits

- The BISP navigator gives an indication, not a decision: only a NADRA/BISP survey sets the real PMT score, and the
  cut-offs and amounts are from official sources checked on 28 Dec 2026, so check them again before relying on them.
- The routing study uses public request text; it has not been tested with real callers or case workers.
- Anything outside the rules goes to a person; the tool never tells someone they are not eligible.

- **Use it:** Published thresholds only. The PMT formula itself is not public, so the tool cannot estimate a score from household details, and thresholds change by board decision; re-check the sources before use.
- **Real-data study:** One classical classifier; English only; CLINC150's out-of-scope requests are not public-service requests.

## Roadmap

- Replace the synthetic programmes with rules transcribed from public eligibility guidance, for example GOV.UK
  pages. Record each rule's source and date.
- Build a test set of hand-written cases with known correct outcomes.
- Compare rule-based, single-agent and multi-agent versions on correctness, how often they ask for a human, and audit
  completeness.

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
make run       # civicbridge --help
make docker    # build the image and run the CLI
```

Every push runs lint and tests on Python 3.10 and 3.12 (GitHub Actions).

## Licence and citation
MIT. See `CITATION.cff`.

## Voice questions

`civicbridge navigate --audio note.ogg` turns a recording, such as a WhatsApp voice note, into text on this computer
with faster-whisper, prints what it heard, and reads it like typed text. This helps people who find typing hard.

## Pages for the household and the adviser

```bash
civicbridge navigate --text "Glasgow mein rehta hoon, umar 34, do bachay 3 aur 7 saal, aamdani kam" \
    --page household.html --case-page case.html
```

- **Household page:** large text and big buttons on a phone. It shows each programme (likely, maybe, or a person
  should check), what to bring and how to apply, with a link to free advice nearby: Citizens Advice, Citizens
  Advice Scotland, Advice NI, or BISP in Pakistan. **Read aloud** uses the phone's own voice, and `--lang ur-roman`
  gives Roman Urdu labels.
- **Case page:** for an advice worker. It shows the facts used, every reason, the evidence still needed, links to
  the rules, anything a person must check, and a notes box, ready to print. It keeps no names or identity numbers.

Both are single HTML files that work offline. A screening is never a refusal; the office decides.

<img src="docs/images/household_page_phone.png" alt="The household page on a phone" width="300">


## Use it as an MCP server

MCP (Model Context Protocol) is the open standard agents and AI apps use to find and call each other's tools.
`civicbridge-mcp` (or `python -m civicbridge_agentbench.mcp_server`) starts civicbridge-agentbench as an MCP server over stdio, with no extra packages:
its commands become tools that MUAVİN, other agents, or any MCP client can call. Commands that serve, send, publish
or delete are not offered, so a person still takes those steps. A client configuration looks like:

```json
{"mcpServers": {"civicbridge": {"command": "civicbridge-mcp"}}}
```

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

## Getting ready for the form

`civicbridge navigate ... --form-guide form.md` explains, for each programme worth applying for, what each part of
the application asks and what to have ready (Universal Credit, Pension Credit, Scottish Child Payment, BISP, CNIC),
with the official page. The person fills in and submits the form themselves.

## One front door with service routing

`civicbridge ask "the bins were missed again, and can I get help with council tax?"` sorts the message: a help
question goes to the screening, a service report goes to the service-routing project (set `ROUTING_CMD` to its
`civicbridge` command, installed in its own environment), which files it with a reference. A message can be both.
