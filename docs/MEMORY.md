# Project handoff memory

Updated 27 October 2026. Workspace: D:\UniRide_Project. Legacy reference:
E:\2nd Semester\Programs\UniRide\CTMS. The legacy reference is unchanged.

The user requested a working semester-three continuation, a 3,000-student
synthetic dataset with one month of attendance, and deployment preparation.
They explicitly chose **deployment files only; do not publish**.
Their final visual direction is #000926 / #0F52BA / #D6E6F3 / #A6C5D7 / #FFFFFF,
with Apple/Samsung hierarchy and restrained 21st.dev-style motion.

Read README.md, IMPLEMENTATION_AUDIT.md, VERIFICATION.md and DEPLOYMENT.md for the
current implementation. The original masterplan/PRD/SRS/SDD remain proposals;
conflicts and unimplemented optional variants are documented in the audit.

Local account details are generated in .local/demo-credentials.json. Never copy
these, .env secrets, private certificates, tokens, or database files into Git.
The generated CSV files are in data/synthetic and are intentionally Git-ignored.
The manifest and validation report are suitable for version control.

Use scripts/run-local.ps1 and scripts/stop-local.ps1 for managed local processes.
Backend tests must explicitly name core transit ids_analytics telemetry; invoking
manage.py test from the repository root without labels can discover zero tests.
The local test environment inherits some installed Python packages; a clean
container dependency installation has not been verified here. Docker is absent.

No hosted deployment, load-test result, production accuracy claim, or full
conformance audit should be inferred from local tests or AST source links.
