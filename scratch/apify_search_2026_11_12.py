"""Run and retrieve a bounded public job search; keep credentials out of output."""
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Remote_Jobs' / 'search_2026_11_12'
OUT.mkdir(exist_ok=True)
TOKEN = next(line.split('=', 1)[1].strip().strip('\"\'')
             for line in (ROOT / '.env').read_text().splitlines()
             if line.startswith('APIFY_API_TOKEN='))

def api(path, body=None):
    request = Request('https://api.apify.com/v2/' + path,
                      data=json.dumps(body).encode() if body is not None else None,
                      headers={'Authorization': 'Bearer ' + TOKEN,
                               'Content-Type': 'application/json'})
    with urlopen(request, timeout=40) as response:
        return json.load(response)

if sys.argv[1] == 'start':
    searches = [
        ('Flutter', 'Indonesia', False),
        ('Senior Mobile Engineer', 'Indonesia', False),
        ('Fullstack Next.js Node.js', 'Indonesia', False),
        ('Laravel React', 'Indonesia', False),
        ('Golang Backend Engineer', 'Indonesia', False),
        ('Flutter Laravel', 'Indonesia', False),
        ('Flutter', 'Indonesia', True),
        ('Senior Flutter worldwide', 'Worldwide', True),
        ('Flutter Node.js', 'Worldwide', True),
        ('Fullstack Next.js Asia', 'Worldwide', True),
    ]
    urls = []
    for keywords, location, remote in searches:
        query = dict(keywords=keywords, location=location, sortBy='DD', f_TPR='r2592000')
        if remote:
            query['f_WT'] = '2'
        urls.append('https://www.linkedin.com/jobs/search/?' + urlencode(query))
    body = dict(urls=urls, limitPerSource=25, datePosted='pastMonth',
                scrapeCompany=True, autoConvertToAiSearch=True)
    (OUT / 'input.json').write_text(json.dumps(body, indent=2))
    run = api('acts/hKByXkMQaC5Qt9UMN/runs?timeout=600&maxItems=250&maxTotalChargeUsd=1.5', body)['data']
    (OUT / 'run.json').write_text(json.dumps(run, indent=2))
elif sys.argv[1] in ('status', 'fetch'):
    saved = json.loads((OUT / 'run.json').read_text())
    run = api('actor-runs/' + saved['id'])['data']
    (OUT / 'run.json').write_text(json.dumps(run, indent=2))
    if sys.argv[1] == 'fetch':
        jobs = api('datasets/' + run['defaultDatasetId'] + '/items?clean=true&limit=1000')
        (OUT / 'jobs_raw.json').write_text(json.dumps(jobs, indent=2))
        print('Fetched records:', len(jobs))
        if jobs:
            print('Fields:', list(jobs[0]))
else:
    raise SystemExit('Use start, status, or fetch')
print(json.dumps({k: run.get(k) for k in ['id', 'status', 'startedAt', 'finishedAt',
                                       'defaultDatasetId', 'usageTotalUsd', 'statusMessage']}))
