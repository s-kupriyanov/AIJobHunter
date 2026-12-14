# Contributing

Thank you for considering a contribution to AI Job Hunter. The project is an early-stage, local-first job discovery tool. Small, focused changes are easiest to review.

## Before you start

1. Search existing issues and pull requests to avoid duplicate work.
2. For a substantial change, open an issue describing the user problem and proposed behavior first.
3. Do not include real candidate profiles, personal data, credentials, or private job-search records in issues, commits, screenshots, or fixtures.

## Pull requests

- Keep changes focused and explain the user-facing behavior.
- Preserve the local-first default and explainable matching model unless an issue explicitly discusses changing it.
- Include or update documentation for configuration, data storage, and user-visible behavior.
- Add regression coverage for behavior changes when the project test suite is introduced.
- Do not add tracking, telemetry, or network calls that transmit candidate profile data.
- State the checks you ran and any limitations in the PR description.

## Development setup

Python 3.11+ is required. The runtime currently uses only the Python standard library.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
ai-job-hunter
```

## Commit and review

Use clear commit messages. Maintainers may ask for changes, decline a contribution that conflicts with the project's scope, or request a separate issue for follow-up work. By submitting a contribution, you agree that it is offered under the repository's MIT license.
