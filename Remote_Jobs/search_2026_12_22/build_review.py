#!/usr/bin/env python3
"""Dump verified Pass 3 ATS/direct pages + LaraJobs key snippet + Himalayas full descriptions."""

import html
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent / "raw"
OUT = Path(__file__).resolve().parent / "pass3_review.txt"

lines = []
def p(s=""):
    lines.append(str(s))

vp3 = json.loads((BASE / "verify_pass3.json").read_text())

p("=== 1. ASHBY FULL JDs ===")
for k, v in vp3["ashby_full"].items():
    p(f"\n--- {k} ---")
    if isinstance(v, str):
        p(v)
        continue
    p(f"TITLE: {v['title']}")
    p(f"LOC: {v['location']} | SEC: {v['secondaryLocations']} | REMOTE: {v['isRemote']} | TYPE: {v['employmentType']}")
    p(f"PUB: {v['publishedAt']} | COMP: {v['compensation']}")
    p(f"URL: {v['jobUrl']}")
    p(f"DESC: {v['description'][:2600]}")

p("\n\n=== 2. CANONICAL FLUTTER (GREENHOUSE) ===")
cf = vp3["canonical_flutter"]
p(f"TITLE: {cf.get('title')} | LOC: {cf.get('location')} | UPD: {cf.get('updated_at')} | URL: {cf.get('absolute_url')}")
p(f"DESC: {cf.get('description', '')[:3000]}")

p("\n\n=== 3. VALTECH FLUTTER (GREENHOUSE EU) ===")
vf = vp3["valtech_flutter"]
p(f"TITLE: {vf.get('title')} | LOC: {vf.get('location')} | UPD: {vf.get('updated_at')}")
p(f"DESC: {vf.get('description', '')[:2000]}")

p("\n\n=== 4. ASPER BROTHERS (SMARTRECRUITERS) ===")
ab = vp3["asper_brothers"]
p(f"NAME: {ab.get('name')} | LOC: {ab.get('location')} | RELEASED: {ab.get('releasedDate')} | TYPE: {ab.get('typeOfEmployment')}")
p(f"APPLY: {ab.get('applyUrl')}")
for sk, sv in (ab.get("jobAd") or {}).items():
    p(f"  [{sk}]: {sv[:1200]}")

p("\n\n=== 5. DIRECT PAGES ===")
for k, v in vp3["direct_pages"].items():
    p(f"\n--- {k} (status={v['status']}) ---")
    p(f"URL: {v['final_url']}")
    p(f"TEXT: {v['text'][:3000]}")

p("\n\n=== 6. ETERNA CAREERS ===")
ec = vp3["eterna_careers"]
p(f"STATUS: {ec['status']} | URL: {ec['final_url']}")
p(f"TEXT: {ec['text'][:2500]}")

p("\n\n=== 7. HIMALAYAS FULL API DESCRIPTIONS ===")
him = json.loads((BASE / "himalayas.json").read_text())
wanted_companies = ("hivex", "fluxweave", "app and website", "wansom", "devshore", "vouch", "doit", "flexq", "jouster", "remotepeople", "seven seven", "energi", "xperteez", "mercor", "trb executive", "human power", "spotter", "nextalpha", "bjak", "auric", "canonical")
for j in him["jobs"]:
    comp = (j.get("companyName") or "").lower()
    if any(w in comp for w in wanted_companies):
        desc = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", j.get("description") or j.get("excerpt") or ""))).strip()
        p(f"\n--- [him] {j.get('companyName')} | {j.get('title')} ---")
        p(f"LOC: {j.get('locationRestrictions')} | TZ: {j.get('timezoneRestrictions')} | TYPE: {j.get('employmentType')} | PAY: {j.get('currency')} {j.get('minSalary')}-{j.get('maxSalary')}")
        p(f"PUB: {j.get('pubDate')} | EXP: {j.get('expiryDate')} | GUID: {j.get('guid')} | APPLY: {j.get('applicationLink')}")
        p(f"DESC: {desc[:1800]}")

OUT.write_text("\n".join(lines), encoding="utf-8")
print("Wrote", len(lines), "lines,", OUT.stat().st_size, "bytes")
