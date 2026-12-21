# Headquarters operating rules

- Git is the canonical source for each project: code, decisions, prompts,
  configuration and operating documents. A dashboard or database view is a
  copy, not a second source of truth.
- Headquarters is for organization records; products have independent
  repositories. The project registry identifies the owner, location and
  canonical branch; never infer a project from a similar name.
- Three roles: headquarters AI, department AI, product AI. A human owner
  retains final authority. An agent may change role only after checking its
  scope, instructions and write permissions.
- First matching write rule determines owner and permitted writers. Handle
  parallel edits with separate branches or worktrees; preserve other edits.
  Check the current remote and local state at start, before writing and at
  completion. Conflicts require review; don't use destructive reset or force.
- Plans and decisions belong in existing canonical ledgers. Handoff contains
  purpose, source/project ID, completed changes, verified evidence, remaining
  work and required authority. No secret or private chat transcript.
- Skills are maintained under the canonical skill registry; use the relevant
  skill, and never treat a skill as expanding permissions.
- Data stores, credentials and production data are outside the public
  template. Record only the authorized reference and actual observed state.
- Run the headquarters audit after an organization change. Record check
  results and distinguish a local test, a Git read-back, and a live service
  check. A local branch status is not proof of remote synchronization.

## Improvement loop

Observe (evidence), decide (priority and next action), update canonical
records and rules (not duplicate logs), then verify and record actual results.
