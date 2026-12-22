# Code Review Drill — Answers

How many of these **11 issues** did you catch? (Spotting 7+ with clear fixes is strong Senior level.)

## Critical (Security / Data Breach)

1. **SQL Injection (`get_workers` & `get_document_url`)**
   - String-interpolating `tenant_id`, `search`, and `doc_id` lets an attacker dump the entire DB (e.g., `' OR '1'='1`).
   - **Fix:** Use parameterized queries (`?` / `$1`).

2. **Broken Tenant Isolation / Trusting Client Input (`get_workers`)**
   - `tenant_id` comes from a query param (`?tenant_id=...`), so anyone can read another company's workers.
   - **Fix:** Extract `tenant_id` exclusively from a verified JWT/session in an auth dependency.

3. **Missing Auth & IDOR / BOLA (`get_document_url`)**
   - No authentication, no role check, no check that `doc_id` belongs to the caller's tenant.
   - **Fix:** Require auth + `WHERE id = ? AND tenant_id = ?`.

4. **Public S3 URL for Sensitive PII (`get_document_url`)**
   - Returns a direct/public S3 URL (`https://.../s3_key`) that never expires and can be leaked or shared.
   - **Fix:** Keep S3 bucket private (KMS-encrypted) and generate a **short-lived presigned URL** (e.g., 1–5 min TTL).

5. **Unauthenticated Webhook — No HMAC Signature Verification (`police_check_webhook`)**
   - Anyone on the internet can POST fake `"status": "verified"` updates!
   - **Fix:** Read raw request bytes and verify `HMAC-SHA256` signature with `hmac.compare_digest` (+ timestamp check against replay).

6. **Logging Sensitive PII (`logger.info(f"Received webhook payload: {data}")`)**
   - Webhook payloads often contain worker names, DOB, ID numbers, and check results (ISO 27001/27701 violation).
   - **Fix:** Log only non-PII metadata (`event_id`, `status`, `tenant_id`, trace ID).

## High (Correctness / Concurrency / Reliability)

7. **No Idempotency (`police_check_webhook`)**
   - Providers retry webhooks on timeouts/5xx. Duplicate deliveries will re-run the HRIS sync and double-process the record.
   - **Fix:** Deduplicate using a unique `event_id` column (`PRIMARY KEY` / `UNIQUE`).

8. **Race Condition & Missing State Machine / Audit Log (`police_check_webhook`)**
   - Non-atomic `SELECT` then `UPDATE` can race with another webhook or manual admin override; a stale `PENDING` webhook could overwrite `COMPLETED`; no immutable audit log is recorded.
   - **Fix:** Wrap in a transaction with `SELECT ... FOR UPDATE` (or optimistic locking `version`), validate allowed transitions, and insert into an append-only `audit_logs` table in the same transaction.

9. **Blocking the Event Loop + Slow Synchronous Webhook (`time.sleep(5)` inside `async def`)**
   - `time.sleep` (or sync HTTP calls) inside `async def` freezes the entire FastAPI event loop. Also, calling a slow external HRIS API synchronously inside a webhook handler causes provider timeouts and retry storms.
   - **Fix:** Verify & enqueue to **SQS / RabbitMQ**, return `202 Accepted` immediately, and sync to HRIS asynchronously in a worker.

## Medium (API Hygiene / Scalability / DoS)

10. **Unbounded Query + `SELECT *` (`get_workers`)**
    - No `LIMIT`/pagination (enables bulk scraping & OOM on large tenants), and `SELECT *` risks leaking internal/sensitive columns.
    - **Fix:** Explicit column list (Pydantic response DTO) + capped pagination (`limit <= 100`).

11. **Shared Global SQLite Connection + Wrong HTTP Status Codes + Error Leak**
    - Global `sqlite3.connect(..., check_same_thread=False)` causes locking/corruption under concurrency (use a scoped DB session/pool per request).
    - Returning `{"error": "not found"}` and `{"error": str(e)}` sends **HTTP 200** and leaks internal stack/DB details to attackers.
    - **Fix:** Raise `HTTPException(status_code=404)` / `500` with generic client messages and log the real exception internally.
