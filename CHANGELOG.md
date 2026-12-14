# Changelog

## 0.1.0b1 — 2026-12-14 (pre-release)

First tester-facing beta of the local-first MVP.

- Set a local profile for roles, skills, required and excluded terms, location, and salary.
- Manually import public listings from RemoteOK.
- See a deterministic match score and the reasons behind it.
- Save roles, mark applications, or dismiss listings; data is stored in local SQLite.
- Run the quality workflow in GitHub Actions on Python 3.11, 3.12, and 3.13.

Known limitations: one job source, manual refresh, rules-based scores that are not hiring probabilities, and no automatic applications. See [Beta testing](BETA_TESTING.md) and [Roadmap](../ROADMAP.md).
