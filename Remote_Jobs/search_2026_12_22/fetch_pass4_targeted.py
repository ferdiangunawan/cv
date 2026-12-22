#!/usr/bin/env python3
"""Pass 4: fetch full remaining sections of Ailytics, Techlumas, memodio, Supabase AI Tooling, Canonical, Yooli, Fluence, Lemon.io + Himalayas API details for deep leads."""

from __future__ import annotations

import html
import json
import re
import ssl
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

OUT_DIR = Path(__file__).resolve().parent
RAW_DIR = OUT_DIR / "raw"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/json,*/*;q=0.8",
}
TAG_RE = re.compile(r"<[^>]+>")
SCRIPT_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.I | re.S)


def strip_html(text: str | None) -> str:
    if not text:
        return ""
    s = SCRIPT_RE.sub(" ", text)
    s = html.unescape(TAG_RE.sub(" ", s))
    return re.sub(r"\s+", " ", s).strip()


def fetch_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
        return r.read().decode("utf-8", errors="replace")


def main() -> None:
    out: dict[str, Any] = {}

    # 1. Remaining parts of already-saved direct pages (past nav menus!)
    vp3 = json.loads((RAW_DIR / "verify_pass3.json").read_text())

    # Re-fetch full text (not capped at 6500) for ailytics, techlumas, memodio, fluence, lemonio, yooli, eternaindonesia
    for k, u in {
        "ailytics": "https://www.ailytics.ai/careers/mobile-engineer-flutter",
        "techlumas": "https://techlumas.com/careers/senior-flutter-developer/",
        "memodio": "https://builtin.com/job/flutter-node-js-fullstack-engineer-f-m-d-fully-remote/11951211",
        "fluence": "https://remotive.com/remote-jobs/software-development/full-stack-developer-2091165",
        "lemonio": "https://remotive.com/remote-jobs/software-development/senior-react-full-stack-developer-2091138",
        "yooli": "https://weworkremotely.com/remote-jobs/yooli-full-time-software-engineer-position-react-and-rest-1",
    }.items():
        try:
            raw = fetch_text(u)
            txt = strip_html(raw)
            # Extract apply links if obvious (mailto, greenhouse, lever, ashby, tally, forms, typeform, notion)
            apply_links = sorted(set(re.findall(r"https?://[^\s\"'<>]*(?:ashbyhq|greenhouse|lever|workable|smartrecruiters|tally\.so|typeform|docs\.google\.com/forms|apply|jobs\.|notion\.site|mailto:)[^\s\"'<>]*", raw, re.I)))[:10]
            out[k] = {"len": len(txt), "tail_text": txt, "apply_links": apply_links}
        except Exception as e:
            out[k] = {"error": str(e)}

    # 2. Full Supabase AI Tooling & Canonical Web Engineer Flutter descriptions (no 6000 cap)
    try:
        sb = json.loads(fetch_text("https://api.ashbyhq.com/posting-api/job-board/supabase?includeCompensation=true"))
        for j in sb.get("jobs", []):
            if j.get("id") == "0055f731-cffa-4c74-9c00-8abfa579873d":
                out["supabase_ai_tooling"] = {
                    "title": j.get("title"),
                    "location": j.get("location"),
                    "publishedAt": j.get("publishedAt"),
                    "jobUrl": j.get("jobUrl"),
                    "compensation": j.get("compensation"),
                    "text": strip_html(j.get("descriptionHtml") or j.get("descriptionPlain")),
                }
    except Exception as e:
        out["supabase_ai_tooling"] = {"error": str(e)}

    try:
        cg = json.loads(fetch_text("https://boards-api.greenhouse.io/v1/boards/canonical/jobs/5150422"))
        out["canonical_flutter_full"] = strip_html(cg.get("content"))
    except Exception as e:
        out["canonical_flutter_full"] = f"ERROR: {e}"

    # 3. Himalayas API full descriptions for top deep leads (querying public API!)
    him_queries = [
        "wansom", "devshore", "vouch", "doit international", "flexq",
        "jouster", "remotepeople", "seven seven", "energi", "xperteez",
        "mercor", "trb executive", "human power bg", "spotter labs",
        "nextalpha", "hivex", "auric",
    ]
    him_details = []
    seen = set()
    for q in him_queries:
        try:
            d = json.loads(fetch_text(f"https://himalayas.app/jobs/api/search?q={urllib.parse.quote(q)}&limit=10"))
            for j in d.get("jobs", []):
                g = j.get("guid") or ""
                if g in seen:
                    continue
                comp = (j.get("companyName") or "").lower()
                title = (j.get("title") or "").lower()
                if q.split()[0] not in comp and q not in comp:
                    continue
                if not re.search(r"flutter|full[\s\-]?stack|fullstack|mobile|laravel|next\.?js|nest\.?js|node|react|vue|electron|software engineer|golang", title):
                    continue
                seen.add(g)
                him_details.append(
                    {
                        "company": j.get("companyName"),
                        "title": j.get("title"),
                        "loc": j.get("locationRestrictions"),
                        "tz": j.get("timezoneRestrictions"),
                        "employmentType": j.get("employmentType"),
                        "currency": j.get("currency"),
                        "minSalary": j.get("minSalary"),
                        "maxSalary": j.get("maxSalary"),
                        "pubDate": j.get("pubDate"),
                        "expiryDate": j.get("expiryDate"),
                        "guid": g,
                        "applicationLink": j.get("applicationLink"),
                        "desc": strip_html(j.get("description") or j.get("excerpt") or ""),
                    }
                )
        except Exception as e:
            him_details.append({"query": q, "error": str(e)})
    out["him_details"] = him_details

    # 4. Also check Eterna portal JSON or API / fullstack roles in Indonesia
    try:
        et_raw = fetch_text("https://portal.eternaindonesia.com/careers")
        out["eterna_roles"] = re.findall(r"(?:Full[\s\-]?Stack|Flutter|Mobile|Next\.?js|NestJS|Node\.?js|Laravel)[^<\"]{0,120}", strip_html(et_raw), re.I)[:20]
    except Exception as e:
        out["eterna_roles"] = [str(e)]

    (RAW_DIR / "pass4_details.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Saved pass4_details.json; him_details:", len(him_details))


if __name__ == "__main__":
    main()
