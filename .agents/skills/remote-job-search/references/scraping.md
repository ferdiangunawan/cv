# Public job discovery and optional Apify scraping

Use web search and employer pages without a paid scrape when that is sufficient. Apify increases discovery coverage; it does not verify geography, pay, or vacancy status.

## Helper

`scripts/apify_jobs.py` uses Python 3.9 or newer and its standard library. It prepares remote LinkedIn search URLs and optionally starts, checks, and downloads a bounded run of `curious_coder/linkedin-jobs-scraper`.

Run from the repository root. Replace the example date/run directory with the actual date and a unique suffix if needed.

```sh
python3 .agents/skills/remote-job-search/scripts/apify_jobs.py prepare \
  --query 'Senior Flutter remote' --query 'Flutter Node.js remote' \
  --location Indonesia --location Worldwide \
  --days 30 --limit-per-source 25 \
  --out Remote_Jobs/search_YYYY-MM-DD
```

Prepare is offline and needs no token. Inspect `input.json` before starting. Search filters are discovery hints: the actor may convert legacy LinkedIn filters to AI-search text, so read full results and re-check the employer requirements.

After establishing an authorized budget for the run:

```sh
python3 .agents/skills/remote-job-search/scripts/apify_jobs.py start \
  --out Remote_Jobs/search_YYYY-MM-DD --env-file .env \
  --max-cost-usd 1.50 --max-items 250 --timeout-seconds 600
python3 .agents/skills/remote-job-search/scripts/apify_jobs.py status \
  --out Remote_Jobs/search_YYYY-MM-DD --env-file .env
python3 .agents/skills/remote-job-search/scripts/apify_jobs.py fetch \
  --out Remote_Jobs/search_YYYY-MM-DD --env-file .env
```

USD 1.50 is an example cap, not standing permission to spend. Honor an existing authorization instead of asking again. The helper reads `APIFY_API_TOKEN` from the environment first, or from an explicitly supplied dotenv file. It does not execute that file or print the token. Never put tokens in command arguments, URLs, saved reports, or Git.

The helper saves a start-attempt marker before issuing the paid POST and refuses a second start in that directory. It does not automatically retry a failed/ambiguous POST. If a timeout occurs, inspect the actor's recent runs in Apify Console and recover the actual run with `status --run-id ACTUAL_RUN_ID`. Do not delete the marker or use a fresh directory to blindly retry an uncertain start. If no run was created, a new attempt must stay within the authorized total spend.

Check status periodically without long blocking waits. `fetch` requires success unless `--allow-partial` is explicitly supplied for a terminal failed/timed-out/aborted run. Partial output is labeled in `download.json`; report it as incomplete. Dataset downloads paginate until an empty page and record actual item count. `maxItems` controls billed items for relevant pricing models, not a guaranteed count of returned records.

If credentials, network access, or the actor fail, retain the run evidence and continue useful web research. Do not start repeated paid runs to overcome sparse results. Broaden queries deliberately and within the remaining authorized budget.

## Sources and output

Check the actor's current input and pricing before a paid run, since community actor behavior can change:

- [Actor input schema](https://apify.com/curious_coder/linkedin-jobs-scraper/input-schema)
- [Start an actor run](https://docs.apify.com/api/v2/actors-runs-post)
- [Read run status](https://docs.apify.com/api/v2/actor-run-get)
- [Read dataset items](https://docs.apify.com/api/v2/dataset-items-get)

Outputs include `input.json`, `start-attempt.json`, `run.json`, `jobs_raw.json`, and `download.json`. Metadata is restricted to operational fields. Raw records may include third-party personal information; inspect and minimize them before any separately authorized publication.

The legacy `scratch/apify_search_2026_11_12.py` is a historical run script. Its fixed directory and query set are not reusable defaults; use the helper for new runs. Deduplicate and verify downloaded jobs following `SKILL.md` before writing a shortlist.
