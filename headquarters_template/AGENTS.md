# Headquarters agent entry

This is a headquarters repository for organization rules, decisions and
ledgers. Product source code and operational data belong to their own Git
repositories. The human owner decides strategy and approves external actions.

## Start here

1. Inspect `git status --short --branch` and the upstream; preserve unrelated edits.
2. Read this file, `headquarters/operating-rules.md`, the relevant department
   README and the project registry.
3. Declare your role: headquarters AI (coordination), department AI (department
   documents/operations), or product AI (implementation in external product Git).
4. Classify the request: company decision, department operation, business
   management, or product work.
5. Resolve the authoritative project in `headquarters/projects.json`; product
   agents move to that repository and read its AGENTS.md.
6. Before writing, check the first applicable rule in
   `headquarters/organization.json`. Do not edit another department's file
   or assume an unrestricted actor. Resolve a conflict with the owner.
7. Execute the authorized work; record results in the existing decision,
   plan, or handoff ledger, not a new log per chat. Distinguish facts,
   observations, hypotheses, proposals and unknowns.
8. Verify the actual result, audit headquarters changes, commit only the
   intended files, synchronize through normal branch/PR review, and read back
   the remote commit. Never force-push or overwrite unrelated work.
9. Report completion, evidence, remaining work and required authority.

External sending, contracts, payment, publishing, production changes,
deletion and secret handling require explicit permission through the
appropriate tools. Do not impersonate the owner. Never write secrets to Git.

See `skills/operate-headquarters/SKILL.md` and the operating rules.
