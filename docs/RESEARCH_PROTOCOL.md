# Research Protocol

## Hypothesis
A coordinated workflow with explicit evidence validation and a safety gate will reduce unsafe finalisation on incomplete or contradictory synthetic cases, potentially at the cost of lower decision coverage.

## Experimental design
- Generate a fixed synthetic scenario set from a documented random seed.
- Evaluate all policies on identical cases (paired evaluation).
- Report accuracy, evidence completeness, unsafe-finalisation rate, human-review rate, and decision coverage.
- Repeat across multiple seeds before making comparative claims.

## Threats to validity
The generator encodes simplified rules and does not represent the legal complexity, institutional variation, or lived experience of real public-service systems. Results are software benchmark results only. The current v0.1.0 implementation is a deterministic multi-agent workflow simulation rather than an LLM-agent experiment.

## Reproducibility checklist
- Record Python version, package version, scenario count, and seed.
- Preserve raw JSON outputs and environment details.
- Do not tune policy logic on the final evaluation seeds.
- Report uncertainty intervals in future versions.
