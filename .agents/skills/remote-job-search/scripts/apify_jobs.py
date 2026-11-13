#!/usr/bin/env python3
"""Prepare remote job searches and manage an explicitly budgeted Apify run."""

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ACTOR = "curious_coder~linkedin-jobs-scraper"
TERMINAL = {"SUCCEEDED", "FAILED", "TIMED-OUT", "ABORTED"}
RUN_FIELDS = (
    "id", "status", "startedAt", "finishedAt", "defaultDatasetId", "usageTotalUsd"
)


def now():
    return datetime.now(timezone.utc).isoformat()


def positive_int(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("Must be a positive integer")
    return number


def positive_money(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("Must be a finite, positive USD amount")
    return number


def write_json(path, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
        f.write("\n")
        temporary = Path(f.name)
    temporary.replace(path)


def get_token(env_file):
    token = os.environ.get("APIFY_API_TOKEN", "").strip()
    if not token and env_file:
        for line in env_file.read_text().splitlines():
            name, separator, value = line.strip().removeprefix("export ").partition("=")
            if separator and name.strip() == "APIFY_API_TOKEN":
                token = value.strip().strip("\"'")
                break
    if not token:
        raise ValueError("Set APIFY_API_TOKEN or supply --env-file; no request sent")
    return token


def api(token, path, body=None):
    request = Request(
        "https://api.apify.com/v2/" + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=40) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"Apify returned HTTP {error.code}; response body withheld") from None
    except ValueError:
        raise RuntimeError("Invalid API response or request; details withheld") from None
    except (URLError, TimeoutError):
        raise RuntimeError("Apify request failed or timed out; do not blindly retry a start") from None


def prepare(args):
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / "start-attempt.json").exists() or (args.out / "run.json").exists():
        raise ValueError("This directory already belongs to a run; choose a new search directory")
    urls = []
    for query in dict.fromkeys(args.query):
        for location in dict.fromkeys(args.location or ["Indonesia", "Worldwide"]):
            params = {
                "keywords": query,
                "location": location,
                "sortBy": "DD",
                "f_TPR": f"r{args.days * 86400}",
                "f_WT": "2",
            }
            urls.append("https://www.linkedin.com/jobs/search/?" + urlencode(params))
    body = {
        "urls": urls,
        "limitPerSource": args.limit_per_source,
        "scrapeCompany": True,
        "autoConvertToAiSearch": True,
    }
    with (args.out / "input.json").open("x") as f:
        json.dump(body, f, indent=2)
        f.write("\n")
    return {"prepared_searches": len(urls), "input": str(args.out / "input.json"), "network_used": False}


def save_run(out, response):
    run = {key: response.get(key) for key in RUN_FIELDS}
    run["checkedAt"] = now()
    write_json(out / "run.json", run)
    return run


def start(args, token):
    if (args.out / "run.json").exists():
        raise ValueError("A run is already recorded here; use status or fetch")
    body = json.loads((args.out / "input.json").read_text())
    if not isinstance(body, dict) or not body.get("urls"):
        raise ValueError("Expected prepared input.json with nonempty search URLs")
    limit = body.get("limitPerSource")
    if type(limit) is not int or limit <= 0:
        raise ValueError("input.json must set a positive limitPerSource")
    options = {
        "maxTotalChargeUsd": args.max_cost_usd,
        "maxItems": args.max_items,
        "timeout": args.timeout_seconds,
        "restartOnError": "false",
    }
    marker = {"attemptedAt": now(), "actor": ACTOR, "options": options}
    try:
        with (args.out / "start-attempt.json").open("x") as f:
            json.dump(marker, f, indent=2)
            f.write("\n")
    except FileExistsError:
        raise ValueError("Start already attempted; inspect Apify Console and recover with status --run-id") from None
    response = api(token, f"acts/{ACTOR}/runs?" + urlencode(options), body)
    return save_run(args.out, response["data"])


def status(args, token):
    saved_path = args.out / "run.json"
    saved = json.loads(saved_path.read_text()) if saved_path.exists() else {}
    run_id = args.run_id or saved.get("id")
    if not run_id or not re.fullmatch(r"[A-Za-z0-9]+", run_id):
        raise ValueError("No valid run ID; supply the actual ID from Apify Console with --run-id")
    if saved.get("id") and saved["id"] != run_id:
        raise ValueError("This directory records a different run ID")
    response = api(token, f"actor-runs/{run_id}")
    args.out.mkdir(parents=True, exist_ok=True)
    return save_run(args.out, response["data"])


def fetch(args, token):
    run = status(args, token)
    if run["status"] not in TERMINAL:
        raise ValueError("Run is not finished; check status later")
    partial = run["status"] != "SUCCEEDED"
    if partial and not args.allow_partial:
        raise ValueError("Run did not succeed; use --allow-partial only to inspect incomplete results")
    dataset = run["defaultDatasetId"]
    if not dataset or not re.fullmatch(r"[A-Za-z0-9]+", dataset):
        raise ValueError("Run has no valid dataset ID")
    items = []
    while True:
        query = urlencode({"format": "json", "offset": len(items), "limit": 1000})
        page = api(token, f"datasets/{dataset}/items?{query}")
        if not isinstance(page, list):
            raise ValueError("Expected a dataset item array")
        if not page:
            break
        items.extend(page)
    write_json(args.out / "jobs_raw.json", items)
    summary = {"runId": run["id"], "status": run["status"], "partial": partial,
               "downloadedAt": now(), "rawItems": len(items), "usageTotalUsd": run["usageTotalUsd"]}
    write_json(args.out / "download.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "start", "status", "fetch"):
        command = commands.add_parser(name)
        command.add_argument("--out", type=Path, required=True)
        if name != "prepare":
            command.add_argument("--env-file", type=Path)
        if name in ("status", "fetch"):
            command.add_argument("--run-id")
        if name == "prepare":
            command.add_argument("--query", action="append", required=True)
            command.add_argument("--location", action="append")
            command.add_argument("--days", type=positive_int, default=30)
            command.add_argument("--limit-per-source", type=positive_int, default=25)
        if name == "start":
            command.add_argument("--max-cost-usd", type=positive_money, required=True)
            command.add_argument("--max-items", type=positive_int, default=250)
            command.add_argument("--timeout-seconds", type=positive_int, default=600)
        if name == "fetch":
            command.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            result = prepare(args)
        else:
            token = get_token(args.env_file)
            result = {"start": start, "status": status, "fetch": fetch}[args.command](args, token)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        # Avoid exposing API bodies, credentials, or malformed input content.
        if isinstance(error, (KeyError, TypeError, json.JSONDecodeError)):
            message = "Unexpected JSON or missing API fields; inspect saved metadata and Apify Console"
        elif isinstance(error, OSError):
            message = f"File operation failed ({type(error).__name__}); check paths and existing output files"
        else:
            message = str(error)
        parser.exit(1, message + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
