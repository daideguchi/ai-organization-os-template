# Current operating harness — source-derived public edition

This edition uses the directory layout, canonical file names, registry fields
and approved shared rules of the maintained headquarters operating harness,
not a reimagined role/task system. Only public-safe operating instructions
and synthetic records are included.

## Actual structure retained

```text
current_harness_template/
  AGENTS.md
  00_社長室/
    会社組織台帳.json
    00_社長ダッシュボード.md
    01_会社組織図.md
    02_責任分担表.md
    構想・計画共有ノート.md
    10_AI組織運用基盤/
      README.md
      00_全社運用ルール.md
      10_記録ルール.md
      20_AIエージェント運用ルール.md
      30_スキル台帳.md
      skills/operate-ai-headquarters/SKILL.md
    20_プロジェクト入口/プロジェクト台帳.json
    30_意思決定/意思決定台帳.md
  10_総務部/90_本部管理ツール/
  20_経理部/
  30_営業部/
  40_開発部/
  50_事業部/
  60_広報部/
  70_法務部/
  80_人事部/00_担当台帳.md
  90_資料保管庫/
```

The ten department IDs and paths, and the separate product-project registry,
follow the current source. The public role IDs, example projects, status
and decisions are placeholders, not the live business records.

## Source correspondence and redaction

| Current source | Public version |
|---|---|
| Operating-system README and company operating rules | Same file names and approved general wording, unchanged |
| Root AGENTS.md | Shared onboarding and work classification retained; private arrangements, service policy and private paths excluded |
| Recording rule | Exact general evidence distinctions and recording format; private purpose, account and business sections removed |
| Agent operation rule | Exact role, authority, handoff, local/Git alignment, learning loop and skill sections; private decision IDs, tool configurations, key storage and business-specific rules excluded |
| Skill registry and headquarters skill | Current generic sections retained; private providers, account and business steps removed |
| Organization registry, project registry, staff/decision/portfolio ledgers | Current portable data shapes, ten departments and references; synthetic values, no live records |
| Private PowerShell headquarters audit | Portable subset in ai_org/current.py: actual cross-check logic ported into Python, not the original script |
| Private portal/credentials/provider integrations, local paths and actual business data | Not published or reproduced |

The earlier English example profile (`headquarters_template`, `ai_org.hq`)
and new task ledger (`ai_org`) remain as explicitly optional examples from
v1.0–1.1. They are not the current headquarters edition.

## Install or verify

Run from the public harness checkout:

```sh
python -m ai_org.current init ./my-headquarters
python -m ai_org.current --root ./my-headquarters audit
python -m ai_org.current --root ./my-headquarters route EXAMPLE-PRODUCT
python -m ai_org.current --root ./my-headquarters check-write --actor AI-DEV --path 40_開発部/README.md
```

The new headquarters is the canonical private Git workspace you configure.
Replace the synthetic project/actor values with your own authorized values.
Keep headquarters separate from product Git repositories. Read its AGENTS.md
and invoke the operate-ai-headquarters skill. This public checkout is not
where private records belong.

## Portable audit correspondence

The current audit's portable checks implemented in this edition are:

- required canonical files, department README and role/decision references;
- duplicate project IDs and aliases, registered department, valid enabled flags;
- portfolio IDs against business list, management record paths, project IDs;
- status project references and >500-line warning;
- writeRules department, owner and writers; use first matching rule with
  PowerShell-style case-insensitive wildcard matching; flag uncovered files
  and unused rules;
- important ledger dates (30-day warning);
- clean Git state and last-fetched upstream divergence; when project/portfolio/
  business status changes, require dashboard changes in the same change set.
  For a committed reviewed range, pass `audit --base COMMIT_SHA`.

The simple portfolio parser intentionally accepts only the documented
synthetic fixed YAML subset, not arbitrary production YAML. Local Git status
does not count as remote synchronization: perform actual fetch, review,
push/merge and remote SHA read-back using approved tooling. Neither the
command nor a role label gives permissions or authenticates identities.

Not yet ported or verified: local drive checks, live product repository
references, private expense and vault structures, private active deployment,
remote portal/provider/DB integration, full enterprise PowerShell audit,
and Windows/macOS runtime validation. This exclusion is deliberate; none
of these checks are represented as passed by the public audit. The private
headquarters is not made public. The maintained public edition is derived
from the actual shared source, but is not a byte-identical export of the
complete live system.
