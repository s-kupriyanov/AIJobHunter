# AI Job Hunter

**A local-first, explainable job discovery and matching tool.** Build one profile, import public remote listings, see why each role matches, and keep your search pipeline on your own computer.

AI Job Hunter is an independent open-source product. It is not a Telegram bot and does not require an AI API key. The first MVP deliberately uses a transparent rules-based matcher so people can inspect and tune why a listing is surfaced.

## What works in the MVP

- A responsive local web interface for discovering and tracking jobs.
- A profile with target roles, skills, must-have terms, excluded terms, locations, and a salary floor.
- A RemoteOK feed adapter, triggered manually by the user.
- A deterministic 0–100 match score with visible reasons for each component.
- A local SQLite database for the profile, imported roles, and saved/applied statuses.
- No account, cloud service, or third-party API key required.

The project is alpha software. The match score is a prioritization aid, not a prediction of interview or hiring outcomes. Feed availability and listing accuracy depend on the source. Always review the original listing.

## Quick start

Requires Python 3.11 or newer. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .
ai-job-hunter
```

Open <http://127.0.0.1:8000>, set your matching profile, then select **Refresh jobs**. The application binds to localhost by default. It stores data at `~/.ai-job-hunter/jobs.sqlite3`.

Configuration:

| Variable | Default | Purpose |
| --- | --- | --- |
| `AI_JOB_HUNTER_DB` | `~/.ai-job-hunter/jobs.sqlite3` | SQLite database path |
| `AI_JOB_HUNTER_HOST` | `127.0.0.1` | Bind address; keep localhost for private use |
| `AI_JOB_HUNTER_PORT` | `8000` | Local web port |

## How matching works

The score combines target title (25 points), skills and keywords (35), must-have terms (20), location (15), and salary evidence (5). A matching excluded term blocks a role from the results. Missing salary data does not hide a job; the interface explains that it could not verify the salary floor. Empty preference groups receive a neutral score so new users can explore the feed.

This is intentionally deterministic and inspectable. The score is not calibrated against hiring outcomes and should not be interpreted as a probability.

## Project layout

```text
jobhunter/
  app.py                 Local HTTP API and server
  matching.py            Explainable matching rules
  storage.py             SQLite persistence
  sources/remoteok.py    RemoteOK adapter
  static/                Browser interface
```

## Privacy and security

Your profile and pipeline are stored locally. The application does not send profile data to RemoteOK; only the public feed is fetched when you click refresh. The default server listens on `127.0.0.1`. Do not expose it to a public network without adding authentication and a hardened deployment setup.

See [SECURITY.md](SECURITY.md) for vulnerability reporting. For source terms and use, follow the source's current policies and review listings on their original pages.

## Roadmap

See [ROADMAP.md](ROADMAP.md). Near-term work focuses on reliability, source attribution, usability, and contributor-friendly maintenance. New adapters should be added only with clear source policies and a reliable way to identify duplicate listings.

## Contributing

Bug reports, thoughtful feature requests, documentation updates, and code contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md) before opening a contribution.

The first public beta is available as [v0.1.0b1](https://github.com/s-kupriyanov/AIJobHunter/releases/tag/v0.1.0b1). See the [beta testing guide](docs/BETA_TESTING.md) for setup steps, a test checklist, and feedback instructions.

## License

MIT. See [LICENSE](LICENSE).
