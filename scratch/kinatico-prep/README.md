# Kinatico Interview — 60-Min Practice Kit

A lightweight practice workspace for a **Senior Fullstack (Python / FastAPI / AWS Serverless / React + TS)** live screen-share interview.

## Contents

| File / Folder | Purpose |
|---|---|
| `CHEATSHEET.md` | Quick syntax lookup: Python/FastAPI, Pydantic v2, AWS Lambda/SQS, RabbitMQ→AWS, React/TS |
| `review_drill.py` | **10-min drill:** Spot the bugs & security issues in a mock PR |
| `review_drill_answers.md` | Answers + fixes for the code-review drill |
| `backend/` | FastAPI starter (`app.py`), pytest suite (`test_app.py`), and reference (`solution.py`) |
| `frontend/` | Vite + React + TS starter (`src/App.tsx`) and reference (`src/App.solution.tsx`) |

---

## Setup

### Backend (uses the existing repo `.venv` — `fastapi` & `uvicorn` are already installed)
```bash
# Optional: install test runner (needed to run pytest)
uv pip install --python /Users/ferdiangunawan/orca/cv/.venv/bin/python pytest httpx

# Run starter app (port 8000)
/Users/ferdiangunawan/orca/cv/.venv/bin/uvicorn app:app --reload --app-dir /Users/ferdiangunawan/orca/cv/scratch/kinatico-prep/backend

# Or run the reference solution to preview:
/Users/ferdiangunawan/orca/cv/.venv/bin/uvicorn solution:app --reload --app-dir /Users/ferdiangunawan/orca/cv/scratch/kinatico-prep/backend

# Run tests against your starter app (or change the import in test_app.py to `solution`)
cd /Users/ferdiangunawan/orca/cv/scratch/kinatico-prep/backend
/Users/ferdiangunawan/orca/cv/.venv/bin/pytest -v
```

### Frontend
```bash
cd /Users/ferdiangunawan/orca/cv/scratch/kinatico-prep/frontend
npm install
npm run dev
```

---

## The 60-Minute Live Coding Brief: Worker Credential Compliance Checker

Build a small multi-tenant service for tracking worker compliance credentials (e.g., Police Check, Working Rights, First Aid).

### 1. Backend (`backend/app.py` — ~30 min)
Assume auth is already verified by an upstream API Gateway/Cognito authorizer and injected via headers `X-Tenant-Id` and `X-User-Id`.

1. **`GET /workers?status=&search=&limit=20`**
   - Return only workers belonging to `X-Tenant-Id`.
   - Cap `limit` at `100` (prevent bulk scraping).
   - Compute `compliance_status` per worker:
     - `missing`: no credentials
     - `expired`: any credential expired (`expires_at < today`) or `status == "failed"`
     - `expiring_soon`: any credential expiring within 30 days
     - `compliant`: otherwise
   - Filter by optional `status` and case-insensitive `search` (worker name).

2. **`POST /workers/{worker_id}/credentials`**
   - Verify the worker belongs to `X-Tenant-Id` (return `404` otherwise—don't leak cross-tenant existence).
   - Validate `expires_at > issued_at` (return `422`).
   - Support `Idempotency-Key` header (scoped per tenant): replaying the same key returns the existing credential without creating a duplicate.
   - Return `201 Created` and append an immutable entry to `AUDIT_LOGS`.

3. **`POST /webhooks/check-result`**
   - Verify `X-Signature` header (`HMAC-SHA256` hex digest of raw request body using `WEBHOOK_SECRET`, using `hmac.compare_digest`). Return `401` if invalid.
   - Deduplicate using `event_id`: if already processed, return `200 {"status": "duplicate"}`.
   - Update the credential's `status` (`verified` / `failed`), ignore stale updates if the credential is marked `manual_override`, and append to `AUDIT_LOGS`.

### 2. Frontend (`frontend/src/App.tsx` — ~20 min)
- Fetch `GET /workers` (sending `X-Tenant-Id: tenant-a`, `X-User-Id: admin-1`).
- Show a table with **Name, Role, Credentials count, Compliance Status badge**.
- Add **debounced search** (300ms) and a **status filter dropdown**.
- Add a clean **Add Credential** form (with client + server error display and refresh on success).
- Handle **loading, error, and empty** states cleanly.

### 3. Verbal Wrap-Up (~10 min — Practice Saying Out Loud)
- How would you move file uploads (PDF certificates) to **S3 presigned URLs**?
- How would you schedule 30-day expiry reminders using **EventBridge Scheduler + SQS + Lambda**?
- How would you prevent **race conditions** and **duplicate webhooks** in PostgreSQL (and how does this compare to RabbitMQ + pessimistic/optimistic locking)?
