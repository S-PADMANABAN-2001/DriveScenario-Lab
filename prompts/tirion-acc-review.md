# Tirion ACC review task

Inspect the implemented ACC cut-in workflow as a code review task. Focus on `src/run_carla_acc.py`, `src/build_acc_report.py`, `scripts/run_omega_acc.mjs`, and `scripts/validate_acc_requirements.mjs`.

Check sensor-data handling, deterministic scenario configuration, evidence/requirement traceability, failure cleanup, and whether report language separates simulator truth from perception. Do not run CARLA or the six-hour runner. Do not edit unrelated code. Report actionable findings with severity, file and line, evidence, and a small suggested fix. If you identify one clear, bounded defect, propose the smallest patch for review; do not commit or push it.

Treat all numeric criteria as project-authored POC values. Do not claim production safety, standards compliance, or VLA support based on the ACC implementation.
