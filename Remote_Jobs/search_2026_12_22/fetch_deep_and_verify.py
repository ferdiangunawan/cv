#!/usr/bin/env python3
"""Pass 2: deeper public feeds (HN full thread, Himalayas Indonesia/worldwide, WWR, LaraJobs) + direct verification."""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

OUT_DIR = Path(__file__).resolve().parent
RAW_DIR = OUT_DIR / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/json,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

TAG_RE = re.compile(r"<[^>]+>")
SCRIPT_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.I | re.S)


def strip_html(text: str | None, max_len: int = 3000) -> str:
    if not text:
        return ""
    s = SCRIPT_RE.sub(" ", text)
    s = html.unescape(TAG_RE.sub(" ", s))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:max_len]


def fetch_url(url: str, timeout: int = 20) -> tuple[int, str, str]:
    req = urllib.request.Request(url, headers=HEADERS)
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            final_url = resp.geturl()
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, final_url, body
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")[:1500]
        except Exception:
            pass
        return e.code, url, body
    except Exception as e:
        return 0, url, f"ERROR: {e}"


def fetch_json(url: str, timeout: int = 20) -> Any:
    status, final_url, body = fetch_url(url, timeout=timeout)
    if status != 200:
        raise RuntimeError(f"HTTP {status} for {url}: {body[:200]}")
    return json.loads(body)


def main() -> None:
    report: dict[str, Any] = {"checked_at": dt.datetime.now(dt.timezone.utc).isoformat()}

    # 1. Deeper Himalayas: country=Indonesia & broader queries & worldwide-friendly filter
    h_extra: dict[str, Any] = {}
    h_seen: set[str] = set()
    h_jobs: list[dict[str, Any]] = []
    h_queries = [
        "https://himalayas.app/jobs/api/search?country=ID&q=flutter&limit=50",
        "https://himalayas.app/jobs/api/search?country=ID&q=full%20stack&limit=50",
        "https://himalayas.app/jobs/api/search?country=ID&q=software%20engineer&limit=50",
        "https://himalayas.app/jobs/api/search?country=ID&q=mobile&limit=50",
        "https://himalayas.app/jobs/api/search?country=ID&q=next.js&limit=50",
        "https://himalayas.app/jobs/api/search?country=ID&q=laravel&limit=50",
        "https://himalayas.app/jobs/api/search?q=flutter%20remote&limit=50",
        "https://himalayas.app/jobs/api/search?q=dart&limit=50",
        "https://himalayas.app/jobs/api/search?q=mobile%20engineer&worldwide=true&limit=50",
        "https://himalayas.app/jobs/api/search?q=full%20stack&worldwide=true&limit=50",
        "https://himalayas.app/jobs/api/search?q=nestjs&limit=50",
        "https://himalayas.app/jobs/api/search?q=nuxt&limit=50",
        "https://himalayas.app/jobs/api/search?q=flutter&offset=50&limit=50",
        "https://himalayas.app/jobs/api/search?q=full%20stack&offset=50&limit=50",
        "https://himalayas.app/jobs/api/search?q=full%20stack&offset=100&limit=50",
        "https://himalayas.app/jobs/api/search?q=react%20node&limit=50",
        "https://himalayas.app/jobs/api/search?q=php%20laravel&limit=50",
        "https://himalayas.app/jobs/api/search?q=flutter&employment_type=Contractor&limit=50",
    ]
    h_errs = []
    for u in h_queries:
        try:
            d = fetch_json(u)
            for j in d.get("jobs", []):
                g = str(j.get("guid") or j.get("applicationLink") or "")
                if g and g in h_seen:
                    continue
                h_seen.add(g)
                h_jobs.append(j)
        except Exception as e:
            h_errs.append(f"{u}: {e}")
    # Also filter for empty locationRestrictions OR Indonesia in locationRestrictions OR Worldwide
    h_eligible = []
    for j in h_jobs:
        locs = j.get("locationRestrictions") or []
        locs_l = [str(x).lower() for x in locs]
        if not locs or any("indonesia" in x or "worldwide" in x or "anywhere" in x for x in locs_l):
            pub_ts = j.get("pubDate")
            pub_d = (
                dt.datetime.fromtimestamp(pub_ts, tz=dt.timezone.utc).strftime("%Y-%m-%d")
                if isinstance(pub_ts, (int, float))
                else ""
            )
            exp_ts = j.get("expiryDate")
            exp_d = (
                dt.datetime.fromtimestamp(exp_ts, tz=dt.timezone.utc).strftime("%Y-%m-%d")
                if isinstance(exp_ts, (int, float))
                else ""
            )
            h_eligible.append(
                {
                    "company": j.get("companyName"),
                    "title": j.get("title"),
                    "guid": j.get("guid"),
                    "applicationLink": j.get("applicationLink"),
                    "locationRestrictions": locs,
                    "timezoneRestrictions": j.get("timezoneRestrictions") or [],
                    "employmentType": j.get("employmentType"),
                    "seniority": j.get("seniority"),
                    "currency": j.get("currency"),
                    "minSalary": j.get("minSalary"),
                    "maxSalary": j.get("maxSalary"),
                    "pubDate": pub_d,
                    "expiryDate": exp_d,
                    "excerpt": strip_html(j.get("excerpt") or j.get("description") or "", 600),
                }
            )
    (RAW_DIR / "himalayas_deep.json").write_text(
        json.dumps({"total": len(h_jobs), "eligible_count": len(h_eligible), "errors": h_errs, "eligible": h_eligible}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    report["himalayas_deep"] = {"total": len(h_jobs), "eligible_count": len(h_eligible), "errors": len(h_errs)}

    # 2. HN Who is Hiring (Dec 2026) — full story children scan
    hn_matches = []
    hn_info = {}
    try:
        sdata = fetch_json("https://hn.algolia.com/api/v1/search_by_date?query=Ask%20HN%3A%20Who%20is%20hiring%3F&tags=story,author_whoishiring&hitsPerPage=3")
        latest = sdata["hits"][0]
        sid = latest["objectID"]
        hn_info = {"story_id": sid, "title": latest["title"], "created_at": latest["created_at"]}
        story = fetch_json(f"https://hn.algolia.com/api/v1/items/{sid}", timeout=30)
        children = story.get("children", [])
        hn_info["total_comments"] = len(children)
        role_re = re.compile(r"\b(flutter|dart|full[\s\-]?stack|fullstack|next\.?js|nuxt|laravel|nest\.?js|nestjs|vue\.?js|react\s+native|golang|product\s+engineer)\b", re.I)
        remote_re = re.compile(r"\b(remote|worldwide|anywhere|distributed|global)\b", re.I)
        for ch in children:
            txt_raw = ch.get("text") or ""
            if not txt_raw:
                continue
            txt = strip_html(txt_raw, 2500)
            if not remote_re.search(txt):
                continue
            if not role_re.search(txt):
                continue
            # Check for non-US-only signals or global/worldwide/APAC/anywhere/contract
            is_strict_us = bool(re.search(r"\b(remote\s*\(us\s*only\)|us\s*only|united states only|must reside in the us|us citizens? only|green card|eu only|uk only|canada only|latam only)\b", txt[:350], re.I))
            is_flutter = bool(re.search(r"\b(flutter|dart)\b", txt, re.I))
            is_world = bool(re.search(r"\b(worldwide|anywhere|global|international|any time\s?zone|asia|apac|asean|indonesia|utc\+?7|contractor|b2b|freelance)\b", txt, re.I))
            if is_flutter or (is_world and not is_strict_us):
                hn_matches.append(
                    {
                        "id": ch.get("id"),
                        "created_at": (ch.get("created_at") or "")[:10],
                        "url": f"https://news.ycombinator.com/item?id={ch.get('id')}",
                        "is_flutter": is_flutter,
                        "is_strict_us": is_strict_us,
                        "text": txt[:1400],
                    }
                )
    except Exception as e:
        hn_info["error"] = str(e)
    (RAW_DIR / "hn_dec2026_full.json").write_text(
        json.dumps({"info": hn_info, "matches": hn_matches}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    report["hn_dec2026_full"] = {**hn_info, "matched": len(hn_matches)}

    # 3. LaraJobs RSS / HTML + WWR categories
    rss_checks = {}
    for name, url in [
        ("wwr_fullstack_v2", "https://weworkremotely.com/categories/remote-full-stack-programming.rss"),
        ("wwr_front", "https://weworkremotely.com/categories/remote-front-end-programming.rss"),
        ("wwr_back", "https://weworkremotely.com/categories/remote-back-end-programming.rss"),
        ("larajobs_rss", "https://larajobs.com/feed.xml"),
        ("larajobs_home", "https://larajobs.com/"),
        ("flutterjobs_net", "https://flutterjobs.net/"),
    ]:
        st, fu, body = fetch_url(url)
        rss_checks[name] = {"status": st, "final_url": fu, "len": len(body)}
        if st == 200:
            (RAW_DIR / f"{name}.txt").write_text(body[:200000], encoding="utf-8")
    report["rss_checks"] = rss_checks

    # 4. Remotive with higher limit? Check total-job-count & search terms
    rem_extra = {}
    for q in ["full-stack", "fullstack", "flutter", "react", "node", "php", "go", "vue", "mobile"]:
        try:
            d = fetch_json(f"https://remotive.com/api/remote-jobs?search={urllib.parse.quote(q)}")
            rem_extra[q] = len(d.get("jobs", []))
            if d.get("jobs"):
                (RAW_DIR / f"remotive_{q}.json").write_text(json.dumps(d["jobs"], indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            rem_extra[q] = f"ERR: {e}"
    report["remotive_extra"] = rem_extra

    # 5. Public ATS boards (Ashby & Greenhouse)
    ats_results: dict[str, Any] = {}
    ashby_slugs = ["yadda", "plane", "supabase", "elevenlabs", "flutterflow", "lightninglabs", "zencastr", "futuremedia", "truelogic", "cal", "linear", "posthog", "raycast", "vercel", "resend", "turbopuffer", "dub", "trigger", "inngest", "clerk", "neon", "fly"]
    ashby_hits = []
    for slug in ashby_slugs:
        try:
            d = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
            jobs = d.get("jobs", [])
            matched = []
            for j in jobs:
                t = j.get("title") or ""
                if re.search(r"(flutter|mobile|full[\s\-]?stack|fullstack|product engineer|software engineer|next\.?js|react|node|golang|laravel)", t, re.I):
                    loc = j.get("location") or ""
                    sec = [x.get("location") for x in (j.get("secondaryLocations") or []) if isinstance(x, dict)]
                    is_rem = j.get("isRemote")
                    matched.append(
                        {
                            "company": slug,
                            "title": t,
                            "location": loc,
                            "secondaryLocations": sec,
                            "isRemote": is_rem,
                            "employmentType": j.get("employmentType"),
                            "publishedAt": (j.get("publishedAt") or "")[:10],
                            "jobUrl": j.get("jobUrl"),
                            "applyUrl": j.get("applyUrl"),
                            "compensation": j.get("compensationTierSummary"),
                        }
                    )
            ats_results[f"ashby:{slug}"] = {"total": len(jobs), "matched": len(matched)}
            ashby_hits.extend(matched)
        except Exception as e:
            ats_results[f"ashby:{slug}"] = {"error": str(e)[:120]}
    (RAW_DIR / "ashby_hits.json").write_text(json.dumps(ashby_hits, indent=2, ensure_ascii=False), encoding="utf-8")

    gh_slugs = ["grafanalabs", "valtech", "okx", "canonical", "gitlab", "automattic", "doist", "buffer", "ghost", "duckduckgo", "sourcegraph", "remote", "deel", "oyster"]
    gh_hits = []
    for slug in gh_slugs:
        try:
            d = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
            jobs = d.get("jobs", [])
            matched = []
            for j in jobs:
                t = j.get("title") or ""
                if re.search(r"(flutter|mobile|full[\s\-]?stack|fullstack|product engineer|next\.?js|laravel)", t, re.I):
                    matched.append(
                        {
                            "company": slug,
                            "title": t,
                            "location": (j.get("location") or {}).get("name"),
                            "updated_at": (j.get("updated_at") or "")[:10],
                            "absolute_url": j.get("absolute_url"),
                        }
                    )
            ats_results[f"greenhouse:{slug}"] = {"total": len(jobs), "matched": len(matched)}
            gh_hits.extend(matched)
        except Exception as e:
            ats_results[f"greenhouse:{slug}"] = {"error": str(e)[:120]}
    (RAW_DIR / "greenhouse_hits.json").write_text(json.dumps(gh_hits, indent=2, ensure_ascii=False), encoding="utf-8")
    report["ats"] = ats_results

    # 6. Verify prior leads + specific discovered URLs
    verify_urls = {
        "ailytics": "https://www.ailytics.ai/careers/mobile-engineer-flutter",
        "memodio_builtin": "https://builtin.com/job/flutter-node-js-fullstack-engineer-f-m-d-fully-remote/11951211",
        "ohana_join": "https://join.com/companies/ohanaentreprisecom/16986062-developpeur-full-stack-node-js-react-flutter",
        "techlumas": "https://techlumas.com/careers/senior-flutter-developer/",
        "asper_smartrec": "https://api.smartrecruiters.com/v1/companies/ASPERBROTHERS/postings/743999812034746",
        "weq_smartrec": "https://api.smartrecruiters.com/v1/companies/WEQTechnologies/postings/743999982348577",
        "anteelo_smartrec": "https://api.smartrecruiters.com/v1/companies/Anteelo/postings/743999979458313",
        "hivex_careers_page": "https://www.careers-page.com/hivex/job/QY65R4WR",
        "syndicode_spinhire": "https://spinhire.io/en/job/27493",
        "xtrm_careersat": "https://careersat.tech/jobs/xtrm-senior-flutter-developer",
        "fluence_remotive": "https://remotive.com/remote-jobs/software-development/full-stack-developer-2090616",
        "lemonio_vue": "https://www.workingnomads.com/jobs/senior-vue-developer-lemonio",
    }
    ver_out = {}
    for k, u in verify_urls.items():
        st, fu, body = fetch_url(u, timeout=15)
        ver_out[k] = {
            "url": u,
            "final_url": fu,
            "status": st,
            "text_preview": strip_html(body, 2200) if st == 200 else body[:300],
        }
    (RAW_DIR / "verify_batch1.json").write_text(json.dumps(ver_out, indent=2, ensure_ascii=False), encoding="utf-8")
    report["verify_batch1_status"] = {k: {"status": v["status"], "len": len(v["text_preview"])} for k, v in ver_out.items()}

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
