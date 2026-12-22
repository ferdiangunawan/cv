#!/usr/bin/env python3
"""Pass 5: extract exact apply/external URLs for top shortlisted leads."""

import json
import re
import ssl
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent / "raw"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/json,*/*;q=0.8",
}

def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=18, context=ssl.create_default_context()) as r:
        return r.read().decode("utf-8", errors="replace")

out = {}

# Ailytics apply link
try:
    h = fetch("https://www.ailytics.ai/careers/mobile-engineer-flutter")
    out["ailytics_hrefs"] = sorted(set(re.findall(r'href="([^"]*(?:apply|ashby|greenhouse|lever|notion|form|tally|typeform|mailto:|linkedin|airtable)[^"]*)"', h, re.I)))
except Exception as e:
    out["ailytics_hrefs"] = [str(e)]

# Memodio direct careers / Built In apply button
try:
    h = fetch("https://builtin.com/job/flutter-node-js-fullstack-engineer-f-m-d-fully-remote/11951211")
    out["memodio_hrefs"] = sorted(set(re.findall(r'https?://[^\s"\'<>]*(?:memodio|ashby|greenhouse|lever|join\.com|personio|recruitee|workable)[^\s"\'<>]*', h, re.I)))[:15]
except Exception as e:
    out["memodio_hrefs"] = [str(e)]

# Fluence email / apply instructions from Remotive page
try:
    h = fetch("https://remotive.com/remote-jobs/software-development/full-stack-developer-2091165")
    emails = sorted(set(re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", h)))
    urls = sorted(set(re.findall(r'https?://[^\s"\'<>]*(?:fluence|apply|ashby|greenhouse|lever|notion|form)[^\s"\'<>]*', h, re.I)))[:15]
    out["fluence_apply"] = {"emails": [e for e in emails if "remotive" not in e.lower()], "urls": urls}
    idx = h.find("pineapple")
    if idx != -1:
        snippet = re.sub(r"<[^>]+>", " ", h[max(0, idx-300):idx+600])
        out["fluence_pineapple_ctx"] = re.sub(r"\s+", " ", snippet).strip()
except Exception as e:
    out["fluence_apply"] = {"error": str(e)}

# Check DoiT Greenhouse/Ashby & Vouch & Wansom AI careers
for k, u in {
    "doit_gh": "https://boards-api.greenhouse.io/v1/boards/doit/jobs",
    "doit_intl_gh": "https://boards-api.greenhouse.io/v1/boards/doitinternational/jobs",
    "wansom_home": "https://wansom.ai/careers",
    "vouch_home": "https://www.vouch.sg/careers",
    "hivex_home": "https://hivex.io/careers",
    "flexq_contact": "https://himalayas.app/jobs/api/search?q=flexq&limit=3",
    "mercor_him": "https://himalayas.app/jobs/api/search?q=mercor%20full%20stack&limit=3",
    "sevenseven_him": "https://himalayas.app/jobs/api/search?q=seven%20seven%20full%20stack&limit=3",
}.items():
    try:
        body = fetch(u)
        if k.endswith("_gh"):
            jobs = json.loads(body).get("jobs", [])
            out[k] = [{"title": j["title"], "loc": (j.get("location") or {}).get("name"), "url": j["absolute_url"]} for j in jobs if re.search(r"indonesia|applied|software|full", j["title"] + str(j.get("location")), re.I)][:10]
        elif k.endswith("_him") or k == "flexq_contact":
            jobs = json.loads(body).get("jobs", [])
            out[k] = [{"company": j.get("companyName"), "title": j.get("title"), "loc": j.get("locationRestrictions"), "pay": f"{j.get('currency')} {j.get('minSalary')}-{j.get('maxSalary')}", "type": j.get("employmentType"), "guid": j.get("guid"), "desc_snip": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", j.get("description") or ""))[:600]} for j in jobs[:3]]
        else:
            out[k] = {"len": len(body), "links": sorted(set(re.findall(r'https?://[^\s"\'<>]*(?:ashby|greenhouse|lever|workable|breezy|career|job)[^\s"\'<>]*', body, re.I)))[:10]}
    except Exception as e:
        out[k] = {"error": str(e)[:200]}

# Also check memodio careers directly
try:
    h = fetch("https://www.memodio.app/en/careers")
    out["memodio_direct"] = {"len": len(h), "links": sorted(set(re.findall(r'https?://[^\s"\'<>]*(?:join|personio|ashby|lever|greenhouse|mailto)[^\s"\'<>]*', h, re.I)))[:10]}
except Exception as e:
    out["memodio_direct"] = {"error": str(e)[:150]}

(BASE / "pass5_apply_links.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(out, indent=2, ensure_ascii=False)[:6000])
