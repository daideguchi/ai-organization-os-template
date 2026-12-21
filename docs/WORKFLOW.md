# Maintainer and agent workflow

## Setup

Keep the harness checkout separate from the private working project. Run
`python -m ai_org --root PROJECT COMMAND` from this checkout. Replace PROJECT
with the path to an existing project and use the appropriate quoting for the
shell. Python 3.10+; no third-party packages are needed.

A trusted operator can copy [examples/policy.json](../examples/policy.json),
edit the actor mapping, and pass `init --policy /path/to/policy.json`.
Every role must be represented. Role labels are `coordinator`, `worker`,
`reviewer`, `human_owner`; IDs are 1–64 ASCII alphanumerics, underscores
or hyphens and begin with an alphanumeric. The policy is pinned by hash at
initialization. Changing it requires a separate reviewed migration; automatic
migration or actor authentication is not implemented.

## Commands

All state-changing commands require an actor and a task ID.

| Command | Additional arguments and effect |
|---|---|
| init | Optional trusted `--policy`; never overwrites existing state |
| create T1 | Coordinator; `--title`, `--owner`, one or more `--scope`, optional `--risk local/external`, repeatable `--depends-on` |
| approve T1 | Human owner; `--note`, records decision for external-risk task, not actual permission |
| claim T1 | Assigned worker; requires dependencies and approvals; rejects overlap |
| check-scope T1 | Assigned active worker; repeatable `--path`; checks candidate path strings |
| block T1 / resume T1 | Assigned worker, `--note`; active lease remains |
| handoff T1 | Active worker; `--to` another worker and `--note`; releases lease and resets external approval |
| submit T1 | Assigned worker; repeatable `--evidence` file paths and `--verification` text |
| review T1 | Independent reviewer; `--decision accept/reject`, `--note`; rechecks bytes before accepting |
| show T1 | Read-only task and event history |
| status | Read-only state counts and tasks |
| audit | Replay, policy/chain check and current evidence drift check |

Exit 0 means the command succeeded; 1 means scope denial or evidence drift;
2 indicates invalid input, state, or I/O. JSON output is machine-readable;
error messages go to stderr. A successful structural audit is not a security
certification or proof that external actions were performed.

## Integrate into agent instructions

1. Read the target project's AGENTS.md, policy and task with `show`; confirm the
   Git source-of-truth branch, upstream and local changes. Do not overwrite
   unrelated work or merge without required checks or approvals.
2. Create and claim a task only as an authorized participant. Use distinct
   actors for worker and reviewer. A human must make actual human decisions;
   do not impersonate the owner using the CLI.
3. Check proposed relative paths before editing. Keep scoped write sets and
   evidence separate across tasks. Check actual Git diffs after editing and
   compare them with the task's scope: `check-scope` does not intercept writes
   or enumerate Git changes.
4. Run actual tests, verify observed results and attach a relevant scoped
   artifact or report; record only truthful verification notes. A blocked
   task must explain the next step. Reviewers reread diff, evidence and tests.
5. Use `audit` before handoff and commit. Commit only approved, sanitized
   project changes; inspect the ledger before sharing. Push and merge using
   normal Git workflows; reread upstream SHA. The harness does not perform
   any of these external operations.
6. For a fresh agent session, give the task ID and project path, not private
   credentials or the entire conversation. Read `show` before resuming.

Use the same pattern with Codex (AGENTS.md), Claude Code (CLAUDE.md reference
to the project instructions), Gemini (GEMINI.md reference), or other agents.
These are manual integration patterns, not tested vendor SDK integrations.

## Ledger and storage

The owner-operated policy and single event history live in `.ai-org/`.
The whole history is replayed on each read; the current view is derived, not
independently edited. Events have a monotonic sequence, previous-event hash
and SHA-256 of canonical JSON. Each mutation uses an exclusive directory
lock and atomic replace within this one filesystem workspace. Stale locks
require a human to inspect the process and recover manually; never auto-clear
a lock. This is not a cross-machine or Git-branch lock.

Keep canonical state in the intended private Git project after reviewing
for sensitive material. With separate worktrees or machines, serialize ledger
updates or reconcile by reviewing and replaying events on the canonical
branch; do not hand-edit competing event hashes or assume local leases
coordinate remote agents. A policy edit or hash mismatch fails closed.
A user with write access can rewrite/re-hash all history; Git history review,
access control, signatures or independent records are needed for stronger
provenance.

Paths are portable, project-relative, exact-spelling scopes; traversal,
reserved paths, duplicate paths and symlink evidence are rejected. Scope
collision checks conservatively ignore case. Artifact files are capped at
32 MiB and event history at 10,000 entries/32 MiB. Scope checks are advisory.
A later legitimate file edit can mark earlier evidence as drifted; preserve
the original evidence separately or open a new task and review the change.
There is no automatic archive, policy migration, distributed queue or
tamper-resistant identity verification in v1.0.0.

See [security boundaries](../SECURITY.md).
