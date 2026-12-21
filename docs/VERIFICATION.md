# v1.0.0 verification record

2026-12-21 (local execution, Linux):

| Environment | Regression tests | Synthetic demo |
|---|---|---|
| Python 3.12.16 | 44/44 passed | Passed |
| Python 3.13.5 | 44/44 passed | Passed |

Both demo executions finished with 8 valid events, two synthetic tasks (one
done and one blocked), no evidence drift, premature external-task claim
rejected, and no external operation performed.

```sh
python -m unittest discover -s tests -v
python -m ai_org.demo
```

Negative tests cover invalid role/assignment, dependencies, overlapping
scopes, external approval, self-review, invalid paths, missing evidence,
changed artifacts, tampering, policy drift, lock contention, malformed JSON,
handoff and CLI exit codes.

Hosted CI, Python 3.10, Windows/macOS, live model integrations, the legacy
portal's runtime, and third-party adoption have not been verified. The CI
workflow is included for reproducibility; this record does not imply a
passing hosted workflow, real approval, or security certification.
