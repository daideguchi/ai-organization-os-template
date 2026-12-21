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

## v1.1.0 headquarters profile (2026-12-21)

Both Linux Python 3.12.16 and 3.13.5 passed 58/58 regression tests (44 task
ledger tests, 14 headquarters profile tests). On both interpreters the
portable template audit checked 15 files without issues. Local Git tests
created a synthetic temporary repository and checked clean/untracked state;
remote read-back remained explicitly false. The actual private enterprise
audit, real project routing or live remote operations are not verified by
these tests. Hosted checks and non-Linux runtimes remain unverified.

## v1.2.0 source-derived current headquarters (2026-12-21)

Linux Python 3.12.16 and 3.13.5: 83/83 tests each (44 task, 14 generic
headquarters and 25 current headquarters tests). Portable current template
audit: 32 files, ten departments, one synthetic project, zero issues and
zero warnings on the recorded test date. Tests cover real Git initialization
and local commits in temporary synthetic repositories, cross-reference
errors, ownership violations, missing file and dashboard-change checks.
The full private PowerShell audit, real business data, external model
execution and live remote synchronization are not verified by these tests.
