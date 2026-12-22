#!/usr/bin/env python3
"""Format pass4_details.json for concise verification review."""

import datetime as dt
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent / "raw"
d = json.loads((BASE / "pass4_details.json").read_text())

lines = []
def p(s=""):
    lines.append(str(s))

for k in ["ailytics", "techlumas", "memodio", "fluence", "lemonio", "yooli"]:
    v = d.get(k, {})
    p(f"\n=== {k.upper()} (len={v.get('len')}) ===")
    if "error" in v:
        p("ERROR: " + v["error"])
        continue
    t = v.get("tail_text", "")
    # Find relevant start offset past nav boilerplate
    for marker in ["Apply for this role", "Overview", "The Role", "About the role", "Job description", "Who we’re looking for", "We’re looking for"]:
        idx = t.find(marker)
        if idx != -1:
            t = t[max(0, idx - 120):]
            break
    p("TEXT: " + t[:4200])
    p("APPLY_LINKS: " + str(v.get("apply_links", [])[:8]))

p("\n=== SUPABASE AI TOOLING ===")
sb = d.get("supabase_ai_tooling", {})
p(f"TITLE: {sb.get('title')} | LOC: {sb.get('location')} | PUB: {sb.get('publishedAt')} | COMP: {sb.get('compensation')}")
p("URL: " + str(sb.get("jobUrl")))
txt = sb.get("text", "")
idx = txt.find("You might be a good fit")
if idx == -1:
    idx = txt.find("What You")
p("TEXT: " + txt[max(0, idx - 50):][:3500])

p("\n=== CANONICAL FLUTTER FULL (reqs & location) ===")
cf = d.get("canonical_flutter_full", "")
idx = cf.find("What we are looking for")
if idx == -1:
    idx = cf.find("The role entails")
p(cf[max(0, idx - 50):][:3500])

p("\n=== ETERNA ROLES ===")
for r in d.get("eterna_roles", []):
    p("- " + r)

p("\n=== HIMALAYAS DETAILS (37) ===")
for j in d.get("him_details", []):
    if "error" in j:
        p(f"ERR {j}")
        continue
    pub = dt.datetime.fromtimestamp(j["pubDate"], tz=dt.timezone.utc).strftime("%Y-%m-%d") if isinstance(j.get("pubDate"), (int, float)) else j.get("pubDate")
    exp = dt.datetime.fromtimestamp(j["expiryDate"], tz=dt.timezone.utc).strftime("%Y-%m-%d") if isinstance(j.get("expiryDate"), (int, float)) else j.get("expiryDate")
    p(f"\n--- {j['company']} | {j['title']} ---")
    p(f"LOC: {j['loc']} | TZ: {j['tz']} | TYPE: {j['employmentType']} | PAY: {j['currency']} {j['minSalary']}-{j['maxSalary']} | PUB: {pub} | EXP: {exp}")
    p(f"GUID: {j['guid']} | APPLY: {j['applicationLink']}")
    p(f"DESC: {j['desc'][:2200]}")

out = Path(__file__).resolve().parent / "pass4_review.txt"
out.write_text("\n".join(lines), encoding="utf-8")
print("Wrote", len(lines), "lines,", out.stat().st_size, "bytes")
