## Testing Ownership and Execution Policy

Cline is responsible for writing meaningful tests, but the human developer controls test execution and verification.

### Cline responsibilities

1. Inspect existing tests before making changes.
2. Write tests before implementing the corresponding functionality (RED phase).
3. Implement the minimum code needed to satisfy the tests (GREEN phase).
4. Refactor implementation without weakening or deleting tests (REFACTOR phase).
5. Keep tests aligned with approved requirements and business rules.
6. Never remove, skip, weaken, or modify assertions simply to make tests pass.
7. Never install, upgrade, downgrade, or remove dependencies without explicit approval.
8. Never use pip. Use uv exclusively when dependency installation is approved.
9. Do not execute pytest, Ruff, coverage, migrations, or other verification commands unless explicitly authorized.
10. Do not claim that tests pass or implementation is verified without actual execution results.
11. Report which test files were created or modified and which requirements they cover.

### Human-controlled verification

1. Cline creates the tests and implementation.
2. Cline reports the exact commands required for verification, but does not execute them.
3. The human developer runs each command manually.
4. The human shares terminal output with ChatGPT.
5. ChatGPT reviews failures, implementation correctness, and test coverage.
6. Cline fixes issues only after receiving an approved correction request.
7. The next phase starts only after human approval.

### RED/GREEN/REFACTOR evidence

Cline must describe the intended RED, GREEN, and REFACTOR stages.

Because Cline does not execute verification commands, it must label those stages as NOT VERIFIED until the human developer runs the corresponding commands.

Never fabricate test results.