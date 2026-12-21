# Contributing

This project welcomes improvements to reliable human/agent handoffs, role
and scope validation, reproducibility and accessible documentation. Keep
changes small and avoid vendor or paid API dependencies in the core.

1. Read AGENTS.md, inspect the latest Git base and keep unrelated changes.
2. Open an issue or PR with the problem, intended scope and test plan.
3. Run `python -m unittest discover -s tests -v` and `python -m ai_org.demo`.
4. Add positive and negative regression cases for new transitions.
5. Review the actual diff and test results; do not mark hosted CI as passed
   if it never ran.

Use synthetic examples only. No private operational records or credentials.
Contributions are under the MIT license.
