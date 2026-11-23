"""Bounded, read-only checks of public career pages. No credentials or retries."""
import concurrent.futures
from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Remote_Jobs" / "search_2026_11_16_sg_jp_my"
TARGETS = {
    "ailytics": "https://www.ailytics.ai/careers/mobile-engineer-flutter",
    "mayfeyr": "https://mayfeyr.com/pages/careers",
    "belli": "https://www.belli.ai/company/careers/engineering",
    "katsana": "https://apps.katsana.com/careers/mid-level-web-application-developer-laravel/",
    "mediatropy": "https://careers.mediatropy.com/job-detail/3",
    "startbahn_ats": "https://herp.careers/v1/startbahn",
    "jitera_talent_pool": "https://ats.jitera.net/careers/OXAsoq4erJkk1NZT7dsv",
    "jitera_senior": "https://ats.jitera.net/careers/vDLFMXeeH5iKd8kGeK9y",
    "nekologic": "https://neko-logic.com/careers/",
    "icar_japan": "https://icarjapan.com/careers",
    "tablecheck": "https://careers.tablecheck.com/jobs",
}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.forms = []
        self.chunks = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style", "noscript"}:
            self.hidden += 1
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "form":
            self.forms.append({k: attrs[k] for k in ("action", "method", "id") if k in attrs})

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.chunks.append(data)


def check(item):
    name, url = item
    row = {"source": name, "requested_url": url, "checked_at": datetime.now().astimezone().isoformat()}
    try:
        req = Request(url, headers={"User-Agent": "CareerResearch/1.0 (public-page verification)"})
        with urlopen(req, timeout=25) as response:
            raw = response.read(2_000_001)
            row.update(http_status=response.status, final_url=response.url, bytes_read=len(raw), truncated=len(raw) > 2_000_000)
            page = Page()
            page.feed(raw[:2_000_000].decode(response.headers.get_content_charset() or "utf-8", errors="replace"))
        visible = " ".join(" ".join(page.chunks).split())
        row["public_emails"] = sorted(set(re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", visible + " " + " ".join(h for h in page.links if h.startswith("mailto:")))))
        row["application_links"] = sorted(set(urljoin(url, h) for h in page.links if any(term in h.lower() for term in ("mailto:", "apply", "career", "jobs", "forms"))))[:35]
        row["forms"] = page.forms
        row["signals"] = {term: term.casefold() in visible.casefold() for term in (
            "Flutter", "Indonesia", "2.5 hours", "careers@", "remote", "not actively hiring", "現在公開中の求人はありません", "日本語必須", "Tokyo / Hybrid", "Talent Pool", "Principal Ruby Engineer"
        )}
        row["visible_text_chars"] = len(visible)
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"
    return row


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    destination = OUT / "source_checks.json"
    if destination.exists():
        raise SystemExit("Refusing to replace an existing run.")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check, TARGETS.items()))
    destination.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    for row in results:
        print(json.dumps({k: row[k] for k in ("source", "http_status", "error", "public_emails", "visible_text_chars") if k in row}, ensure_ascii=False))
