> **Earlier generic public profile (v1.1.0).** For the source-derived current headquarters structure use [CURRENT_HARNESS.md](CURRENT_HARNESS.md) and `ai_org.current`.

# Headquarters harness — public operating profile

The maintained public headquarters profile follows the current operating
pattern of the AI organization: one Git canonical source per project,
separate headquarters and product repositories, three AI roles, registry
routing, first-match write ownership, existing ledgers, skills, verified
handoff and audit. It is a sanitized reusable reconstruction, not a mirror
of a live private repository. No real business projects, identities,
credentials, portal data, or provider configurations are included.

The original v1.0.0 task CLI is an **optional supplementary workflow ledger**,
not the production headquarters harness.

## Bootstrap the real structure

From this checkout:

```sh
python -m ai_org.hq init ./example-headquarters
python -m ai_org.hq --root ./example-headquarters audit
python -m ai_org.hq --root ./example-headquarters route EXAMPLE-PRODUCT
python -m ai_org.hq --root ./example-headquarters check-write --actor dev-agent --path departments/development/README.md
```

The synthetic example reference is not an actual product. Replace the
actors and project registry with your own authorized private configuration,
initialize Git in that directory, and commit the reviewed, sanitized files.
Give your agent the new headquarters AGENTS.md. Do not put your private
headquarters under the public source repository's tracked files.

## Source of truth and private/public boundary

| Current operating pattern | Public representative |
|---|---|
| Headquarters AGENTS entry and common rules | headquarters_template/AGENTS.md and headquarters/operating-rules.md |
| Headquarters / department / project AI roles | actor registry and entry instructions |
| Organization registry with first-match writeRules | headquarters/organization.json; check-write |
| Product registry and independent product Git | headquarters/projects.json; route |
| Existing plan, decision, handoff and dashboard ledgers | headquarters/ Markdown documents |
| Canonical skills | headquarters/skills.json and skills/operate-headquarters/SKILL.md |
| Git status, branch and local upstream checks | git-status |
| Headquarters audit | audit, optional --require-clean |
| Private account management, actual businesses, enterprise portal and provider workflows | excluded, not implemented in public profile |

`audit` checks required files, registry validity, department documents, skill
paths, and first-match rules for tracked and nonignored untracked files.
Outside Git it checks available template files. `git-status` reads local Git
state and local upstream divergence without fetching. It **does not**
confirm remote state. Follow the actual Git fetch, scoped commit, PR review,
merge, push and upstream read-back process in your own environment. No
external operation is performed by the CLI. The actual private enterprise
PowerShell audit has additional checks that are not reproduced here.

Write-rule patterns match using case-sensitive shell-style wildcard matching
over the whole relative path (the asterisk can cross directory separators).
The first matching rule wins, including a deny caused by absence from its
writer list. Actor labels are not actual authentication or OS authorization.
This is cooperative tooling, not a security sandbox.

## Public profile versus optional CLI

Use the headquarters profile for organization policies, source-of-truth
routing, and audit. Use the separate `python -m ai_org` task ledger only when
a team needs explicit task leases, approvals, evidence hashes and reviews.
The two stores do not synchronize automatically. Do not represent the
optional ledger as existing production organization data.
