# AI Job Hunter beta testing

Thanks for trying the first public pre-release, `v0.1.0b1`. AI Job Hunter is an open-source, local-first tool for collecting remote job listings, comparing them with a candidate's preferences, and keeping a simple application pipeline. This version is an early MVP: matching uses visible rules, not an AI model or a prediction of hiring outcomes.

## What to check

- Whether setup and startup work on your operating system and Python version.
- Whether the profile form is clear and remains saved after restarting the app.
- Whether the RemoteOK refresh works and the listing links open the original post.
- Whether match scores and their explanations make sense for your profile.
- Whether saving, marking applied, dismissing, and filtering jobs work as expected.
- What feels confusing, slow, inaccessible, or missing.

## Run locally

Requires Python 3.11 or newer and an internet connection to refresh the public RemoteOK feed. From a terminal:

```bash
git clone https://github.com/s-kupriyanov/AIJobHunter.git
cd AIJobHunter
git checkout v0.1.0b1
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
ai-job-hunter
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Open <http://127.0.0.1:8000>. If the default port is busy, stop the app, set `AI_JOB_HUNTER_PORT` to another local port (for example `8001`), restart it, and open that port. Keep the server bound to `127.0.0.1`.

## Suggested test session

1. Enter a few target roles and keywords, for example `Product Manager, Technical Project Manager` and `SaaS, Python, stakeholder management`.
2. Add a required term such as `remote`, an excluded term such as `unpaid`, a location such as `Europe`, and optionally a salary floor. Save the profile.
3. Click **Refresh jobs**. The app imports up to 100 current public listings from RemoteOK; the first run needs internet access. If RemoteOK is unavailable, try later and report the displayed error.
4. Open several listings and compare the score and reason labels with the title, description, location, salary, and your profile. Excluded terms should keep matching roles out of active results. Unknown salary should remain visible with an explanation.
5. Save one role, mark another as applied, and dismiss a third. Try the status filter, restart the app, and check that your profile and statuses persist.
6. Report anything surprising, including cases where a score seems misleading or a listing cannot be opened.

For a code-level check, run the same commands as CI:

```bash
python -m compileall -q jobhunter
python -m unittest discover -s tests -v
```

## Data and limitations

The app stores your profile, imported listings, and statuses in `~/.ai-job-hunter/jobs.sqlite3` by default. Profile data is not sent to RemoteOK. Clicking refresh requests its public feed; listing descriptions and links come from that source. The app displays RemoteOK as the source and links to the original listing, as required by its API terms. Review listings on the source site before acting on them.

The score is deterministic and only reflects the configured rules. It is not a probability of being interviewed or hired. Listings may be stale, inaccurate, or restricted by country. The app does not apply to jobs, contact employers, upload a résumé, or provide a hosted account. Do not expose the local server to a public network.

## Send feedback

Open a [GitHub issue](https://github.com/s-kupriyanov/AIJobHunter/issues) and include:

- The release (`v0.1.0b1`), operating system, and `python --version`.
- What you did, what you expected, and what happened instead.
- The exact error text, if any. Remove names, email addresses, résumé details, and other personal information first.

Feature ideas can use the repository's feature request template. Please do not attach your local SQLite database or candidate profile; a small anonymized example is enough.

## Invitation to testers

> I’m inviting a few people to test the first beta of AI Job Hunter: an open-source app that runs on your computer, imports public remote-job listings, explains why each listing matches your preferences, and helps track saved/applied roles. It’s an early MVP, so matching is rule-based and there is only one feed source; it does not submit applications or send your profile to a cloud service.
>
> If you have Python 3.11+, please try the setup and test session in [the beta guide](https://github.com/s-kupriyanov/AIJobHunter/blob/main/docs/BETA_TESTING.md). In particular, check profile saving, refresh, score explanations, the job statuses, and whether everything persists after restart. Please report your OS/Python version, steps, expected result, and actual result in [GitHub Issues](https://github.com/s-kupriyanov/AIJobHunter/issues). Don’t include personal résumé or profile data. Thank you!
