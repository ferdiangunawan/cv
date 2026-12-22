#!/usr/bin/env python3
"""Pass 3: fetch full official job descriptions from ATS APIs & employer pages for verification."""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

OUT_DIR = Path(__file__).resolve().parent
RAW_DIR = OUT_DIR / "raw"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/json,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
TAG_RE = re.compile(r"<[^>]+>")
SCRIPT_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.I | re.S)


def strip_html(text: str | None, max_len: int = 8000) -> str:
    if not text:
        return ""
    s = SCRIPT_RE.sub(" ", text)
    s = html.unescape(TAG_RE.sub(" ", s))
    return re.sub(r"\s+", " ", s).strip()[:max_len]


def fetch_url(url: str, timeout: int = 20) -> tuple[int, str, str]:
    req = urllib.request.Request(url, headers=HEADERS)
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return resp.status, resp.geturl(), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, url, e.read().decode("utf-8", errors="replace")[:1000] if hasattr(e, "read") else ""
    except Exception as e:
        return 0, url, f"ERROR: {e}"


def fetch_json(url: str) -> Any:
    st, fu, body = fetch_url(url)
    if st != 200:
        raise RuntimeError(f"HTTP {st} for {url}")
    return json.loads(body)


def main() -> None:
    out: dict[str, Any] = {"checked_at": dt.datetime.now(dt.timezone.utc).isoformat()}

    # 1. Ashby full JDs (includeCompensation=true)
    ashby_full = {}
    for slug, wanted in [
        ("yadda", ["c7d1a5f8-f65e-4747-bc3d-db827de866e1"]),
        ("plane", ["4fcbc554-e00b-4964-9af6-db0f59964634", "9abf509a-e3e6-4806-b457-ef31ed9adc7f"]),
        ("flutterflow", ["a45343e4-ba41-4a6d-817c-897cc9ecfdb5"]),
        ("supabase", [
            "e569b7f7-fa8f-4139-86f6-4f52b456882d",
            "b75ba81e-54cc-4393-a575-bc41776b0113",
            "0055f731-cffa-4c74-9c00-8abfa579873d",
            "d0d03493-8266-4cbc-ae78-cef4195e171d",
            "3ab0b926-c9b5-4197-aff2-88d5bf009e13",
        ]),
        ("futuremedia", ["97cc7d56-816c-4ae2-84bc-fd27ea1924a6"]),
    ]:
        try:
            d = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
            for j in d.get("jobs", []):
                jid = j.get("id") or ""
                if any(w in (j.get("jobUrl") or "") or w == jid for w in wanted):
                    ashby_full[f"{slug}:{jid}"] = {
                        "title": j.get("title"),
                        "location": j.get("location"),
                        "secondaryLocations": j.get("secondaryLocations"),
                        "isRemote": j.get("isRemote"),
                        "employmentType": j.get("employmentType"),
                        "publishedAt": j.get("publishedAt"),
                        "jobUrl": j.get("jobUrl"),
                        "applyUrl": j.get("applyUrl"),
                        "compensation": j.get("compensation"),
                        "description": strip_html(j.get("descriptionHtml") or j.get("descriptionPlain"), 6000),
                    }
        except Exception as e:
            ashby_full[f"{slug}:ERROR"] = str(e)
    out["ashby_full"] = ashby_full

    # 2. Greenhouse full JD: Canonical Web Engineer JS/TS/Flutter
    try:
        cg = fetch_json("https://boards-api.greenhouse.io/v1/boards/canonical/jobs/5150422")
        out["canonical_flutter"] = {
            "title": cg.get("title"),
            "location": (cg.get("location") or {}).get("name"),
            "updated_at": cg.get("updated_at"),
            "absolute_url": cg.get("absolute_url"),
            "description": strip_html(cg.get("content"), 6000),
        }
    except Exception as e:
        out["canonical_flutter"] = {"error": str(e)}

    # 3. ASPER BROTHERS SmartRecruiters full JSON
    try:
        ab = fetch_json("https://api.smartrecruiters.com/v1/companies/ASPERBROTHERS/postings/743999812034746")
        out["asper_brothers"] = {
            "name": ab.get("name"),
            "company": ab.get("company"),
            "location": ab.get("location"),
            "releasedDate": ab.get("releasedDate"),
            "typeOfEmployment": ab.get("typeOfEmployment"),
            "applyUrl": ab.get("applyUrl"),
            "jobAd": {
                k: strip_html(v.get("text", ""), 3000)
                for k, v in (ab.get("jobAd", {}).get("sections", {}) or {}).items()
                if isinstance(v, dict)
            },
        }
    except Exception as e:
        out["asper_brothers"] = {"error": str(e)}

    # 4. Direct web pages (full body stripped!)
    direct_pages = {
        "ailytics": "https://www.ailytics.ai/careers/mobile-engineer-flutter",
        "techlumas": "https://techlumas.com/careers/senior-flutter-developer/",
        "memodio_builtin": "https://builtin.com/job/flutter-node-js-fullstack-engineer-f-m-d-fully-remote/11951211",
        "syndicode_spinhire": "https://spinhire.io/en/job/27493",
        "xtrm_careersat": "https://careersat.tech/jobs/xtrm-senior-flutter-developer",
        "fluence_remotive": "https://remotive.com/remote-jobs/software-development/full-stack-developer-2091165",
        "lemonio_remotive": "https://remotive.com/remote-jobs/software-development/senior-react-full-stack-developer-2091138",
        "fansapi_wwr": "https://weworkremotely.com/remote-jobs/fansapi-technical-support-engineer-laravel-php",
        "yooli_wwr": "https://weworkremotely.com/remote-jobs/yooli-full-time-software-engineer-position-react-and-rest-1",
        "proxify_wwr": "https://weworkremotely.com/remote-jobs/proxify-ab-senior-fullstack-developer-react-js-node-js-6",
    }
    pages_out = {}
    for k, u in direct_pages.items():
        st, fu, body = fetch_url(u, timeout=18)
        pages_out[k] = {
            "url": u,
            "final_url": fu,
            "status": st,
            "text": strip_html(body, 6500) if st == 200 else body[:500],
        }
    out["direct_pages"] = pages_out

    # 5. Himalayas individual job HTML pages for top shortlisted ones (to get real external Apply link & full text!)
    him_urls = {
        "hivex_flutter": "https://himalayas.app/companies/hivex/jobs/flutter-developer-933154849",
        "wansom_ai": "https://himalayas.app/companies/wansom-ai/jobs/senior-full-stack-engineer-next-js-typescript",
        "devshore_laravel": "https://himalayas.app/companies/devshore-partners/jobs/senior-php-laravel-developer-remote-cet-timezone",
        "vouch_fs_id": "https://himalayas.app/companies/vouch/jobs/full-stack-engineer-remote-indonesia-based",
        "doit_ai_id": "https://himalayas.app/companies/doit-international/jobs/applied-software-engineer-ai-native",
        "flexq_electron": "https://himalayas.app/companies/flexq/jobs/contract-full-stack-engineer-electron-typescript",
        "jouster_deeplaw": "https://himalayas.app/companies/jouster/jobs/senior-full-stack-ai-engineer-deeplaw-7265200202",
        "remotepeople_mobile": "https://himalayas.app/companies/remote-people/jobs/mobile-engineer-apac",
        "seven_seven_fs": "https://himalayas.app/companies/seven-seven/jobs/full-stack-developer",
        "energi_fs": "https://himalayas.app/companies/energi/jobs/full-stack-developer",
        "xperteez_fs": "https://himalayas.app/companies/xperteez-technology/jobs/sr-full-stack-software-engineer-global-remote-contract",
        "human_power_js": "https://himalayas.app/companies/human-power-bg/jobs/senior-full-stack-javascript-developer",
        "spotter_labs": "https://himalayas.app/companies/spotter-labs/jobs/remote-fullstack-engineer-react-django-ai-systems-5341916289",
        "hivex_laravel_pt": "https://himalayas.app/companies/hivex/jobs/php-laravel-developer-9548583357",
        "hivex_nestjs": "https://himalayas.app/companies/hivex/jobs/backend-developer-nestjs-8881375120",
        "app_website_fl_laravel": "https://himalayas.app/companies/app-and-website-llc/jobs/flutter-laravel-developer-full-time-remote",
        "fluxweave": "https://himalayas.app/companies/fluxweave/jobs/senior-react-flutter-engineer-100-remote",
        "nextalpha_fs": "https://himalayas.app/companies/nextalpha-nu-dawn/jobs/full-stack-engineer",
        "mercor_fs": "https://himalayas.app/companies/mercor/jobs/full-stack-engineer-fully-remote-upto-130-hr",
        "trb_rn": "https://himalayas.app/companies/trb-executive-search-limited/jobs/senior-react-native-developer-remote-europe-or-apac-trading",
    }
    him_out = {}
    for k, u in him_urls.items():
        st, fu, body = fetch_url(u, timeout=15)
        him_out[k] = {
            "url": u,
            "final_url": fu,
            "status": st,
            "text": strip_html(body, 5000) if st == 200 else body[:400],
        }
    out["himalayas_pages"] = him_out

    # 6. Check Eterna Indonesia careers & Yooli/WWR actual links from wwr_all.json
    et_st, et_fu, et_body = fetch_url("https://www.eternaindonesia.com/careers", timeout=15)
    out["eterna_careers"] = {"status": et_st, "final_url": et_fu, "text": strip_html(et_body, 5000) if et_st == 200 else et_body[:400]}

    # 7. Check Valtech Greenhouse EU API (Senior Flutter)
    try:
        vg = fetch_json("https://boards-api.greenhouse.io/v1/boards/valtech/jobs/5083061101")
        out["valtech_flutter"] = {
            "title": vg.get("title"),
            "location": (vg.get("location") or {}).get("name"),
            "updated_at": vg.get("updated_at"),
            "description": strip_html(vg.get("content"), 4000),
        }
    except Exception as e:
        out["valtech_flutter"] = {"error": str(e)}

    (RAW_DIR / "verify_pass3.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = {
        "ashby_full": list(ashby_full.keys()),
        "canonical_flutter": "ok" if "description" in out.get("canonical_flutter", {}) else out.get("canonical_flutter"),
        "asper_brothers": "ok" if "jobAd" in out.get("asper_brothers", {}) else out.get("asper_brothers"),
        "direct_pages": {k: v["status"] for k, v in pages_out.items()},
        "himalayas_pages": {k: v["status"] for k, v in him_out.items()},
        "eterna_careers": et_st,
        "valtech_flutter": "ok" if "description" in out.get("valtech_flutter", {}) else out.get("valtech_flutter"),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
