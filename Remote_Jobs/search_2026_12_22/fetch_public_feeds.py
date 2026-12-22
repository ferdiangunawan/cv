#!/usr/bin/env python3
"""Fetch fresh remote Flutter and Fullstack jobs from public documented APIs & RSS feeds."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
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
    "User-Agent": "RemoteJobSearchBot/1.0 (personal job search; +https://github.com/ferdiangunawan)",
    "Accept": "application/json, application/rss+xml, application/xml, text/xml, */*",
}

FLUTTER_RE = re.compile(r"\b(flutter|dart)\b", re.I)
FULLSTACK_RE = re.compile(
    r"\b(full[\s\-]?stack|fullstack|next\.?js|nuxt\.?js|laravel|nestjs|nest\.js|node\.?js|vue\.?js|react\s+native)\b",
    re.I,
)
STACK_HINT_RE = re.compile(
    r"\b(flutter|dart|next\.?js|react|vue|nuxt|typescript|node\.?js|nestjs|express|laravel|php|golang|\bgo\b|python|fastapi|postgres|postgresql|supabase|firebase|three\.?js|ai|rag|llm|mcp|mobile)\b",
    re.I,
)
EXCLUDE_ROLE_RE = re.compile(
    r"\b(sales|marketing|recruiter|designer|ux\s+designer|ui\s+designer|product\s+manager|project\s+manager|customer\s+support|account\s+executive|copywriter|seo|hr\s+manager|finance|accountant|legal|data\s+entry|qa\s+manual)\b",
    re.I,
)

TAG_RE = re.compile(r"<[^>]+>")


def strip_html(text: str | None, max_len: int = 800) -> str:
    if not text:
        return ""
    s = html.unescape(TAG_RE.sub(" ", text))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:max_len]


def fetch_bytes(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.read()


def fetch_json(url: str, timeout: int = 20) -> Any:
    data = fetch_bytes(url, timeout=timeout)
    return json.loads(data.decode("utf-8", errors="replace"))


def save_json(name: str, payload: Any) -> None:
    (RAW_DIR / f"{name}.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def matches_role(title: str, tags: list[str], desc: str) -> str | None:
    title_l = title.lower()
    joined_tags = " ".join(tags)
    blob = f"{title} {joined_tags} {desc[:1200]}"
    if EXCLUDE_ROLE_RE.search(title) and not (
        FLUTTER_RE.search(title) or FULLSTACK_RE.search(title)
    ):
        return None
    has_flutter = bool(FLUTTER_RE.search(title) or FLUTTER_RE.search(joined_tags))
    if not has_flutter and FLUTTER_RE.search(desc[:1500]):
        if "mobile" in title_l or "ios" in title_l or "android" in title_l or "software" in title_l or "app" in title_l:
            has_flutter = True
    has_fullstack = bool(
        FULLSTACK_RE.search(title)
        or (
            ("engineer" in title_l or "developer" in title_l)
            and FULLSTACK_RE.search(joined_tags)
        )
        or ("product engineer" in title_l and STACK_HINT_RE.search(blob))
        or (
            ("software engineer" in title_l or "web developer" in title_l)
            and re.search(r"\b(next\.?js|laravel|nestjs|full[\s\-]?stack|node\.?js)\b", desc[:1000], re.I)
        )
    )
    if has_flutter and has_fullstack:
        return "flutter+fullstack"
    if has_flutter:
        return "flutter"
    if has_fullstack:
        return "fullstack"
    return None


def main() -> None:
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    source_stats: dict[str, Any] = {}
    candidates: list[dict[str, Any]] = []

    # 1. Himalayas API (search endpoints + recent feed)
    himalayas_seen: set[str] = set()
    himalayas_items: list[dict[str, Any]] = []
    himalayas_urls = [
        "https://himalayas.app/jobs/api/search?q=flutter&limit=50",
        "https://himalayas.app/jobs/api/search?q=full%20stack&limit=50",
        "https://himalayas.app/jobs/api/search?q=fullstack&limit=50",
        "https://himalayas.app/jobs/api/search?q=laravel&limit=50",
        "https://himalayas.app/jobs/api/search?q=nextjs&limit=50",
        "https://himalayas.app/jobs/api/search?q=golang&limit=50",
        "https://himalayas.app/jobs/api?limit=50&offset=0",
        "https://himalayas.app/jobs/api?limit=50&offset=50",
    ]
    h_errors = []
    for url in himalayas_urls:
        try:
            data = fetch_json(url)
            jobs = data.get("jobs", []) if isinstance(data, dict) else []
            for j in jobs:
                guid = str(j.get("guid") or j.get("applicationLink") or j.get("title", ""))
                if guid in himalayas_seen:
                    continue
                himalayas_seen.add(guid)
                himalayas_items.append(j)
        except Exception as exc:
            h_errors.append(f"{url}: {exc}")
    save_json("himalayas", {"count": len(himalayas_items), "errors": h_errors, "jobs": himalayas_items})
    h_matched = 0
    for j in himalayas_items:
        title = j.get("title") or ""
        desc = strip_html(j.get("description") or j.get("excerpt") or "", 1800)
        tags = list(j.get("categories") or []) + list(j.get("parentCategories") or [])
        cat = matches_role(title, tags, desc)
        if not cat:
            continue
        h_matched += 1
        pub_ts = j.get("pubDate")
        pub_date = (
            dt.datetime.fromtimestamp(pub_ts, tz=dt.timezone.utc).strftime("%Y-%m-%d")
            if isinstance(pub_ts, (int, float))
            else str(pub_ts or "")
        )
        exp_ts = j.get("expiryDate")
        exp_date = (
            dt.datetime.fromtimestamp(exp_ts, tz=dt.timezone.utc).strftime("%Y-%m-%d")
            if isinstance(exp_ts, (int, float))
            else str(exp_ts or "")
        )
        min_s, max_s, cur = j.get("minSalary"), j.get("maxSalary"), j.get("currency")
        salary = f"{cur or ''} {min_s}-{max_s}".strip() if (min_s or max_s) else None
        candidates.append(
            {
                "source": "himalayas",
                "category": cat,
                "company": j.get("companyName") or "",
                "title": title,
                "url": j.get("guid") or j.get("applicationLink") or "",
                "apply_url": j.get("applicationLink") or "",
                "location_restrictions": j.get("locationRestrictions") or [],
                "timezone_restrictions": j.get("timezoneRestrictions") or [],
                "employment_type": j.get("employmentType") or "",
                "seniority": j.get("seniority") or [],
                "salary": salary,
                "date_posted": pub_date,
                "expiry_date": exp_date,
                "snippet": desc[:700],
            }
        )
    source_stats["himalayas"] = {"raw": len(himalayas_items), "matched": h_matched, "errors": h_errors}

    # 2. Remotive API
    remotive_seen: set[int] = set()
    remotive_items: list[dict[str, Any]] = []
    r_errors = []
    for url in [
        "https://remotive.com/api/remote-jobs?category=software-dev&limit=200",
        "https://remotive.com/api/remote-jobs?search=flutter",
        "https://remotive.com/api/remote-jobs?search=laravel",
        "https://remotive.com/api/remote-jobs?search=nextjs",
        "https://remotive.com/api/remote-jobs?search=golang",
    ]:
        try:
            data = fetch_json(url)
            for j in data.get("jobs", []):
                jid = j.get("id")
                if jid in remotive_seen:
                    continue
                remotive_seen.add(jid)
                remotive_items.append(j)
        except Exception as exc:
            r_errors.append(f"{url}: {exc}")
    save_json("remotive", {"count": len(remotive_items), "errors": r_errors, "jobs": remotive_items})
    r_matched = 0
    for j in remotive_items:
        title = j.get("title") or ""
        desc = strip_html(j.get("description") or "", 1800)
        tags = list(j.get("tags") or [])
        cat = matches_role(title, tags, desc)
        if not cat:
            continue
        r_matched += 1
        candidates.append(
            {
                "source": "remotive",
                "category": cat,
                "company": j.get("company_name") or "",
                "title": title,
                "url": j.get("url") or "",
                "apply_url": j.get("url") or "",
                "location_restrictions": [j.get("candidate_required_location") or ""],
                "timezone_restrictions": [],
                "employment_type": j.get("job_type") or "",
                "seniority": [],
                "salary": j.get("salary") or None,
                "date_posted": (j.get("publication_date") or "")[:10],
                "expiry_date": "",
                "tags": tags[:15],
                "snippet": desc[:700],
            }
        )
    source_stats["remotive"] = {"raw": len(remotive_items), "matched": r_matched, "errors": r_errors}

    # 3. RemoteOK API
    rok_items: list[dict[str, Any]] = []
    rok_errors = []
    try:
        data = fetch_json("https://remoteok.com/api")
        if isinstance(data, list):
            rok_items = [x for x in data if isinstance(x, dict) and x.get("position")]
    except Exception as exc:
        rok_errors.append(str(exc))
    save_json("remoteok", {"count": len(rok_items), "errors": rok_errors, "jobs": rok_items})
    rok_matched = 0
    for j in rok_items:
        title = j.get("position") or ""
        desc = strip_html(j.get("description") or "", 1800)
        tags = list(j.get("tags") or [])
        cat = matches_role(title, tags, desc)
        if not cat:
            continue
        rok_matched += 1
        smin, smax = j.get("salary_min"), j.get("salary_max")
        salary = f"USD {smin}-{smax}" if (smin or smax) else None
        candidates.append(
            {
                "source": "remoteok",
                "category": cat,
                "company": j.get("company") or "",
                "title": title,
                "url": j.get("url") or "",
                "apply_url": j.get("apply_url") or j.get("url") or "",
                "location_restrictions": [j.get("location") or ""],
                "timezone_restrictions": [],
                "employment_type": "",
                "seniority": [],
                "salary": salary,
                "date_posted": (j.get("date") or "")[:10],
                "expiry_date": "",
                "tags": tags[:15],
                "snippet": desc[:700],
            }
        )
    source_stats["remoteok"] = {"raw": len(rok_items), "matched": rok_matched, "errors": rok_errors}

    # 4. Jobicy API
    jobicy_seen: set[Any] = set()
    jobicy_items: list[dict[str, Any]] = []
    j_errors = []
    for url in [
        "https://jobicy.com/api/v2/remote-jobs?count=50&tag=flutter",
        "https://jobicy.com/api/v2/remote-jobs?count=50&tag=full-stack",
        "https://jobicy.com/api/v2/remote-jobs?count=50&tag=fullstack",
        "https://jobicy.com/api/v2/remote-jobs?count=50&tag=laravel",
        "https://jobicy.com/api/v2/remote-jobs?count=50&tag=golang",
        "https://jobicy.com/api/v2/remote-jobs?count=50&tag=node",
        "https://jobicy.com/api/v2/remote-jobs?count=50&geo=anywhere&industry=dev",
        "https://jobicy.com/api/v2/remote-jobs?count=50&geo=apac&industry=dev",
    ]:
        try:
            data = fetch_json(url)
            for j in data.get("jobs", []):
                jid = j.get("id") or j.get("url")
                if jid in jobicy_seen:
                    continue
                jobicy_seen.add(jid)
                jobicy_items.append(j)
        except Exception as exc:
            j_errors.append(f"{url}: {exc}")
    save_json("jobicy", {"count": len(jobicy_items), "errors": j_errors, "jobs": jobicy_items})
    j_matched = 0
    for j in jobicy_items:
        title = j.get("jobTitle") or ""
        desc = strip_html(j.get("jobDescription") or j.get("jobExcerpt") or "", 1800)
        tags = list(j.get("jobIndustry") or [])
        cat = matches_role(title, tags, desc)
        if not cat:
            continue
        j_matched += 1
        smin, smax, cur, per = (
            j.get("annualSalaryMin"),
            j.get("annualSalaryMax"),
            j.get("salaryCurrency"),
            "year",
        )
        salary = f"{cur or ''} {smin}-{smax}/{per}".strip() if (smin or smax) else None
        candidates.append(
            {
                "source": "jobicy",
                "category": cat,
                "company": j.get("companyName") or "",
                "title": title,
                "url": j.get("url") or "",
                "apply_url": j.get("url") or "",
                "location_restrictions": [j.get("jobGeo") or ""],
                "timezone_restrictions": [],
                "employment_type": ", ".join(j.get("jobType") or []),
                "seniority": [j.get("jobLevel") or ""] if j.get("jobLevel") else [],
                "salary": salary,
                "date_posted": (j.get("pubDate") or "")[:10],
                "expiry_date": "",
                "snippet": desc[:700],
            }
        )
    source_stats["jobicy"] = {"raw": len(jobicy_items), "matched": j_matched, "errors": j_errors}

    # 5. WorkingNomads API
    wn_items: list[dict[str, Any]] = []
    wn_errors = []
    try:
        data = fetch_json("https://www.workingnomads.com/api/exposed_jobs/")
        if isinstance(data, list):
            wn_items = data
    except Exception as exc:
        wn_errors.append(str(exc))
    save_json("workingnomads", {"count": len(wn_items), "errors": wn_errors, "jobs": wn_items})
    wn_matched = 0
    for j in wn_items:
        title = j.get("title") or ""
        desc = strip_html(j.get("description") or "", 1800)
        tags_raw = j.get("tags") or ""
        tags = [t.strip() for t in tags_raw.split(",") if t.strip()] if isinstance(tags_raw, str) else list(tags_raw)
        cat = matches_role(title, tags, desc)
        if not cat:
            continue
        wn_matched += 1
        candidates.append(
            {
                "source": "workingnomads",
                "category": cat,
                "company": j.get("company_name") or "",
                "title": title,
                "url": j.get("url") or "",
                "apply_url": j.get("url") or "",
                "location_restrictions": [j.get("location") or ""],
                "timezone_restrictions": [],
                "employment_type": "",
                "seniority": [],
                "salary": None,
                "date_posted": (j.get("pub_date") or "")[:10],
                "expiry_date": "",
                "tags": tags[:15],
                "snippet": desc[:700],
            }
        )
    source_stats["workingnomads"] = {"raw": len(wn_items), "matched": wn_matched, "errors": wn_errors}

    # 6. Arbeitnow API (pages 1..4)
    arb_items: list[dict[str, Any]] = []
    arb_errors = []
    for p in range(1, 5):
        try:
            data = fetch_json(f"https://www.arbeitnow.com/api/job-board-api?page={p}")
            batch = data.get("data", []) if isinstance(data, dict) else []
            arb_items.extend(batch)
            if not batch:
                break
        except Exception as exc:
            arb_errors.append(f"page {p}: {exc}")
    save_json("arbeitnow", {"count": len(arb_items), "errors": arb_errors, "jobs": arb_items})
    arb_matched = 0
    for j in arb_items:
        if not j.get("remote"):
            continue
        title = j.get("title") or ""
        desc = strip_html(j.get("description") or "", 1800)
        tags = list(j.get("tags") or [])
        cat = matches_role(title, tags, desc)
        if not cat:
            continue
        arb_matched += 1
        ts = j.get("created_at")
        pub_date = (
            dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).strftime("%Y-%m-%d")
            if isinstance(ts, (int, float))
            else ""
        )
        candidates.append(
            {
                "source": "arbeitnow",
                "category": cat,
                "company": j.get("company_name") or "",
                "title": title,
                "url": j.get("url") or "",
                "apply_url": j.get("url") or "",
                "location_restrictions": [j.get("location") or ""],
                "timezone_restrictions": [],
                "employment_type": ", ".join(j.get("job_types") or []),
                "seniority": [],
                "salary": None,
                "date_posted": pub_date,
                "expiry_date": "",
                "tags": tags[:15],
                "snippet": desc[:700],
            }
        )
    source_stats["arbeitnow"] = {"raw": len(arb_items), "matched": arb_matched, "errors": arb_errors}

    # 7. We Work Remotely RSS & LaraJobs RSS
    for feed_name, feed_url in [
        ("wwr_fullstack", "https://weworkremotely.com/categories/remote-full-stack-programming.rss"),
        ("wwr_all", "https://weworkremotely.com/remote-jobs.rss"),
        ("larajobs", "https://larajobs.com/feed"),
    ]:
        f_errors = []
        f_items = []
        f_matched = 0
        try:
            xml_bytes = fetch_bytes(feed_url)
            root = ET.fromstring(xml_bytes)
            for item in root.findall("./channel/item"):
                title_raw = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                desc = strip_html(item.findtext("description") or "", 1800)
                region = (item.findtext("region") or "").strip()
                job_type = (item.findtext("type") or "").strip()
                company = ""
                title = title_raw
                if ": " in title_raw:
                    parts = title_raw.split(": ", 1)
                    company, title = parts[0].strip(), parts[1].strip()
                rec = {
                    "title": title,
                    "company": company,
                    "url": link,
                    "pubDate": pub,
                    "region": region,
                    "type": job_type,
                    "desc": desc,
                }
                f_items.append(rec)
                cat = matches_role(title, [feed_name], desc)
                if not cat and feed_name == "larajobs":
                    cat = "fullstack"
                if not cat:
                    continue
                f_matched += 1
                candidates.append(
                    {
                        "source": feed_name,
                        "category": cat,
                        "company": company,
                        "title": title,
                        "url": link,
                        "apply_url": link,
                        "location_restrictions": [region] if region else [],
                        "timezone_restrictions": [],
                        "employment_type": job_type,
                        "seniority": [],
                        "salary": None,
                        "date_posted": pub[:16],
                        "expiry_date": "",
                        "snippet": desc[:700],
                    }
                )
        except Exception as exc:
            f_errors.append(str(exc))
        save_json(feed_name, {"count": len(f_items), "errors": f_errors, "jobs": f_items})
        source_stats[feed_name] = {"raw": len(f_items), "matched": f_matched, "errors": f_errors}

    # 8. HN "Who is hiring?" latest thread via Algolia
    hn_errors = []
    hn_items = []
    hn_matched = 0
    try:
        search_url = "https://hn.algolia.com/api/v1/search_by_date?query=Ask%20HN%3A%20Who%20is%20hiring%3F&tags=story,author_whoishiring&hitsPerPage=3"
        search_data = fetch_json(search_url)
        hits = search_data.get("hits", [])
        if hits:
            latest = hits[0]
            story_id = latest.get("objectID")
            story_title = latest.get("title")
            story_date = (latest.get("created_at") or "")[:10]
            # fetch matching top-level comments via Algolia search
            for kw in ["flutter", "full stack", "fullstack", "nextjs", "laravel", "golang"]:
                q = urllib.parse.quote(kw)
                c_url = f"https://hn.algolia.com/api/v1/search?query={q}&tags=comment,story_{story_id}&hitsPerPage=100"
                cdata = fetch_json(c_url)
                for h in cdata.get("hits", []):
                    if str(h.get("parent_id")) != str(story_id):
                        continue
                    cid = h.get("objectID")
                    if any(x.get("id") == cid for x in hn_items):
                        continue
                    text = strip_html(h.get("comment_text") or "", 2000)
                    if not re.search(r"\bremote\b", text, re.I):
                        continue
                    first_line = text.split(" | ")[0:4]
                    header = " | ".join(first_line)[:160]
                    hn_items.append(
                        {
                            "id": cid,
                            "story_title": story_title,
                            "story_date": story_date,
                            "header": header,
                            "text": text,
                            "url": f"https://news.ycombinator.com/item?id={cid}",
                        }
                    )
                    cat = "flutter" if FLUTTER_RE.search(text) else "fullstack"
                    if FLUTTER_RE.search(text) and FULLSTACK_RE.search(text):
                        cat = "flutter+fullstack"
                    hn_matched += 1
                    candidates.append(
                        {
                            "source": f"hn_{story_date}",
                            "category": cat,
                            "company": header.split("|")[0].strip()[:80],
                            "title": header,
                            "url": f"https://news.ycombinator.com/item?id={cid}",
                            "apply_url": f"https://news.ycombinator.com/item?id={cid}",
                            "location_restrictions": [],
                            "timezone_restrictions": [],
                            "employment_type": "",
                            "seniority": [],
                            "salary": None,
                            "date_posted": (h.get("created_at") or story_date)[:10],
                            "expiry_date": "",
                            "snippet": text[:900],
                        }
                    )
    except Exception as exc:
        hn_errors.append(str(exc))
    save_json("hn_whoishiring", {"count": len(hn_items), "errors": hn_errors, "items": hn_items})
    source_stats["hn_whoishiring"] = {"raw": len(hn_items), "matched": hn_matched, "errors": hn_errors}

    # Deduplicate candidates by normalized (company, title) or canonical url
    deduped: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for c in candidates:
        u = c["url"].split("?")[0].rstrip("/").lower()
        k2 = f"{c['company'].strip().lower()}|{c['title'].strip().lower()}"
        if u and u in seen_keys:
            continue
        if k2 != "|" and k2 in seen_keys:
            continue
        if u:
            seen_keys.add(u)
        if k2 != "|":
            seen_keys.add(k2)
        deduped.append(c)

    output = {
        "fetched_at": now_iso,
        "source_stats": source_stats,
        "total_matched": len(candidates),
        "total_deduped": len(deduped),
        "candidates": deduped,
    }
    (OUT_DIR / "candidates.json").write_text(
        json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps({"fetched_at": now_iso, "source_stats": source_stats, "total_deduped": len(deduped)}, indent=2))


if __name__ == "__main__":
    main()
