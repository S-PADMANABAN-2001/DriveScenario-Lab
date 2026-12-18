# DriveScenario Lab — Replay POC

> Illustrative synthetic fixture only; not CARLA or vehicle evidence.

Run: `REPLAY-POC-001`

All limits are explicitly labelled POC demo parameters, not OEM or regulatory criteria.

## ACC — Adjacent vehicle cuts into ACC following gap

Does the host vehicle maintain the demo time-headway criterion after a controlled cut-in?

| Variant | Metric | Status |
|---|---:|---|
| Baseline POC behavior | 0.833 s | INVESTIGATE |
| Candidate POC response | 1.227 s | PASS |

References: REF-ACC-01, REF-ACC-02

## LDWS — Unintended departure on a curved lane with faded markings

Does a lower-visibility proxy correspond to adequate warning lead in this controlled example?

| Variant | Metric | Status |
|---|---:|---|
| Baseline POC behavior | 0.400 s | INVESTIGATE |
| Candidate POC response | 0.900 s | PASS |

References: REF-LDWS-01, REF-LDWS-02, REF-CARLA-02
