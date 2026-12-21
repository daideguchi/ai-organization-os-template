# Security policy

The maintained harness is a cooperative local workflow ledger, not a
security boundary. It cannot authenticate actor names, constrain a separate
agent process, validate factual claims or confer real authority. Human
approval events are a record of a decision, not authorization credentials.

Use trusted local filesystem permissions, normal Git code review, and
separate tool-level authorization. Do not run it against attacker-controlled
shared directories; symlink checks and local locks do not prevent filesystem
races by hostile processes. Do not include credentials, tokens, customer
data, personal information or private incident logs in policies, titles,
notes or artifacts. Artifact bytes are hashed, not copied into the ledger,
but filenames and human notes remain visible in Git. The historical portal
is separate, local-only and not security-audited in this release.

Report security issues via GitHub private vulnerability reporting if enabled.
Otherwise open a sanitized issue requesting a private channel before sharing
sensitive details. Provide the affected version, a synthetic reproducer,
expected behavior and observed behavior. Do not include real secrets.
