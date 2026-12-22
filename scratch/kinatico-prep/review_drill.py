"""
CODE REVIEW DRILL (10 minutes)
Pretend a mid-level developer opened a PR with this file for Kinatico's
worker credential service. List every bug, security risk, and production
issue you can find — then check `review_drill_answers.md`.
"""

import logging
import sqlite3
import time
from fastapi import FastAPI, Request

app = FastAPI()
logger = logging.getLogger(__name__)
conn = sqlite3.connect("compliance.db", check_same_thread=False)


@app.get("/workers")
def get_workers(tenant_id: str, search: str = ""):
    query = f"SELECT * FROM workers WHERE tenant_id = '{tenant_id}' AND name LIKE '%{search}%'"
    rows = conn.execute(query).fetchall()
    return {"workers": rows}


@app.get("/documents/{doc_id}")
def get_document_url(doc_id: str):
    row = conn.execute(f"SELECT s3_key FROM documents WHERE id = '{doc_id}'").fetchone()
    if not row:
        return {"error": "not found"}
    return {"url": f"https://kinatico-docs-prod.s3.amazonaws.com/{row[0]}"}


@app.post("/webhooks/police-check")
async def police_check_webhook(request: Request):
    data = await request.json()
    logger.info(f"Received webhook payload: {data}")

    try:
        worker_id = data["worker_id"]
        new_status = data["status"]

        # Simulate calling a slow external HRIS sync API
        time.sleep(5)

        cur = conn.execute("SELECT status FROM checks WHERE worker_id = ?", (worker_id,))
        row = cur.fetchone()
        if row:
            conn.execute(
                "UPDATE checks SET status = ? WHERE worker_id = ?",
                (new_status, worker_id),
            )
            conn.commit()
        return {"ok": True}
    except Exception as e:
        return {"error": str(e)}
