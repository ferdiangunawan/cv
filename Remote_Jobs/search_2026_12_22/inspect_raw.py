#!/usr/bin/env python3
"""Summarize pass 2 raw datasets for manual review."""

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent / "raw"

print("=== HIMALAYAS DEEP (Flutter/Fullstack/Mobile/Web) ===")
hd = json.loads((BASE / "himalayas_deep.json").read_text())
for j in hd["eligible"]:
    t = j["title"] or ""
    if re.search(r"flutter|dart|full[\s\-]?stack|fullstack|mobile|next\.?js|nuxt|laravel|nest\.?js|node\.?js|vue|react|\bgo\b|golang|product engineer|software engineer", t, re.I):
        print(f"- {j['company']} | {t} | loc={j['locationRestrictions']} | tz={j['timezoneRestrictions']} | type={j['employmentType']} | pay={j['currency']} {j['minSalary']}-{j['maxSalary']} | pub={j['pubDate']} | exp={j['expiryDate']} | app={j['applicationLink']}")

print("\n=== HN DEC 2026 FULL ===")
hn = json.loads((BASE / "hn_dec2026_full.json").read_text())
print(hn["info"])
for m in hn["matches"]:
    print(f"- [{m['created_at']}] flutter={m['is_flutter']} strict_us={m['is_strict_us']} {m['url']}\n  {m['text'][:350]}")

print("\n=== ASHBY HITS ===")
ash = json.loads((BASE / "ashby_hits.json").read_text())
for j in ash:
    print(f"- {j['company']} | {j['title']} | loc={j['location']} | sec={j['secondaryLocations']} | rem={j['isRemote']} | type={j['employmentType']} | pub={j['publishedAt']} | pay={j['compensation']} | {j['jobUrl']}")

print("\n=== GREENHOUSE HITS ===")
gh = json.loads((BASE / "greenhouse_hits.json").read_text())
for j in gh:
    print(f"- {j['company']} | {j['title']} | loc={j['location']} | upd={j['updated_at']} | {j['absolute_url']}")

print("\n=== REMUVIVE (remotive.json actual URLs) ===")
rem = json.loads((BASE / "remotive.json").read_text())
for j in rem["jobs"]:
    print(f"- {j['company_name']} | {j['title']} | loc={j['candidate_required_location']} | type={j['job_type']} | pay={j['salary']} | date={j['publication_date'][:10]} | {j['url']}")

print("\n=== LARAJOBS HOME LINKS ===")
lj = (BASE / "larajobs_home.txt").read_text()
# Extract job links & nearby text
for m in re.finditer(r'href="(/job/\d+)"[^>]*>(.*?)</a>', lj, re.S):
    txt = re.sub(r"<[^>]+>", " ", m.group(2))
    txt = re.sub(r"\s+", " ", txt).strip()
    print(f"- https://larajobs.com{m.group(1)} | {txt[:200]}")

print("\n=== VERIFY BATCH 1 ===")
vb = json.loads((BASE / "verify_batch1.json").read_text())
for k, v in vb.items():
    print(f"\n[{k}] status={v['status']} final={v['final_url']}\n  {v['text_preview'][:450]}")
