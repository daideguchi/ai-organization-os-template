# AI Organization OS — AI組織OS

**A Git-friendly, local-first harness for managing AI agents as a team.**

The public **headquarters harness** represents the current AI organization
operating model: a shared AGENTS entry, three AI roles, independent product
Git repositories, registry-based routing and ownership, canonical records,
skills, Git verification and audit. It is a sanitized reusable public profile,
not a mirror of the private organization.

**v1.2.0** · **MIT** · Python 3.10+ · Offline, standard library only

- [Current source-derived headquarters and setup](docs/CURRENT_HARNESS.md) · [Earlier generic example](docs/HEADQUARTERS.md)
- [日本語の導入ガイド](docs/README.ja.md)
- [Optional task/evidence workflow](docs/WORKFLOW.md)
- [Security boundaries](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Verification](docs/VERIFICATION.md)

## Use the current headquarters harness

The **source-derived current edition** uses the same ten-department Japanese
structure, root AGENTS entry, canonical registry and ledger paths, and
public-safe shared operating rules as the maintained headquarters.
Only synthetic examples and portable checks are included.

```sh
python -m ai_org.current init ./example-headquarters
python -m ai_org.current --root ./example-headquarters audit
python -m ai_org.current --root ./example-headquarters route EXAMPLE-PRODUCT
```

See [current source correspondence and audit coverage](docs/CURRENT_HARNESS.md).
The full private PowerShell audit and live portal/business integrations are
not reproduced here. The v1.1 English example profile and v1.0 task/evidence
workflow are optional earlier public examples, not the production headquarters
harness.

## Try it in two commands

From this repository:

```sh
python -m ai_org.demo
python -m unittest discover -s tests -v
```

The demo creates a temporary synthetic project, records a scoped task, checks allowed paths, captures evidence, records independent review, rejects premature work on an approval-required task, and verifies the ledger. No AI subscription, API key, network or external operation is required.

## What the harness does

| Component | Implemented behavior |
|---|---|
| Role registry | Coordinator, worker, independent reviewer, human owner |
| Task ledger | Explicit task IDs, dependencies, states and handoffs |
| Scope coordination | Detect overlapping active scopes and check candidate paths |
| Approval records | Require human-owner role decision for tasks classified as external; reset on handoff |
| Verification | Capture SHA-256 of scoped artifact files; require evidence before review |
| Review | Reject self-review; accept or request rework; verify artifact bytes before acceptance |
| Audit | Replay events, validate state transitions and hash-chain integrity, report evidence drift |
| Agent integration | JSON CLI plus AGENTS.md and portable workflow instructions |

The original Japanese organization rules, templates, seed records and local portal remain available in their existing paths. They are historical/manual resources: the new ledger is the maintained executable core, and the historical portal is **not** connected to this new ledger.

## Use it with an agent

Run commands from this checkout; `--root` points to your separate, existing project directory. The default policy uses **synthetic role labels**. A real operator should create a trusted policy with their own actors before initializing.

```sh
python -m ai_org --root /path/to/project init
python -m ai_org --root /path/to/project create T1 --actor coordinator --owner builder --title "Write release notes" --scope docs
python -m ai_org --root /path/to/project claim T1 --actor builder
python -m ai_org --root /path/to/project check-scope T1 --actor builder --path docs/release.md
```

After the worker actually creates the scoped artifact and performs its independent checks:

```sh
python -m ai_org --root /path/to/project submit T1 --actor builder --evidence docs/release.md --verification "Manually reviewed the document and source references"
python -m ai_org --root /path/to/project review T1 --actor reviewer --decision accept --note "Independently checked the evidence and scope"
python -m ai_org --root /path/to/project audit
```

For real work, the worker and reviewer must be distinct authorized participants; copying the example is not a genuine independent review. The example is illustrative, and commands that involve a real project require the actual file to exist.

## Important limits

This is a **local workflow and record-keeping harness**, not an autonomous agent runner, OS sandbox, authentication service, or remote lock manager. Actor names and approval records are not authenticated identities or permission tokens. The CLI does not execute shell commands, launch agents, authorize external actions, push commits, or enforce arbitrary file writes. SHA-256 verifies bytes, not factual truth, safety, or quality. Human approval and external security controls remain necessary. See [security boundaries](SECURITY.md).

Your project ledger is `.ai-org/policy.json` and `.ai-org/ledger.json`. Keep it in a private Git repository if it contains internal context; inspect before committing. The public template repository must never receive private operational records.

## Original templates

- `10_構想と議論` — organization principles
- `20_ルールと統治` — governance and authority
- `30_開発とデータ` — development and source-of-truth patterns
- `40_導入と使い方` — original onboarding guides
- `50_書式とテンプレート`, `60_すぐ使うセット` — reusable templates and legacy portal
- `70_事業別パック` — organization use cases

[MIT license](LICENSE). The maintained core is intentionally model- and vendor-neutral.
