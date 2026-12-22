# Interview Cheatsheet — Python/FastAPI, AWS Serverless, React/TS

## 1. FastAPI & Pydantic v2 Essentials

```python
from datetime import date
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field, model_validator

app = FastAPI()

# Auth dependency (in prod: decode & verify JWT, NEVER trust body tenant_id)
def get_tenant_id(x_tenant_id: str | None = Header(default=None)) -> str:
    if not x_tenant_id:
        raise HTTPException(status_code=401, detail="Missing tenant header")
    return x_tenant_id

# Pydantic v2 validation
class CredentialCreate(BaseModel):
    kind: str = Field(min_length=2, max_length=64)
    issued_at: date
    expires_at: date

    @model_validator(mode="after")
    def check_dates(self) -> "CredentialCreate":
        if self.expires_at <= self.issued_at:
            raise ValueError("expires_at must be after issued_at")
        return self

# Query params + response status
@app.get("/workers")
def list_workers(
    limit: int = Query(default=20, ge=1, le=100),
    tenant_id: str = Depends(get_tenant_id),
):
    ...

# HMAC webhook verification (MUST read raw bytes BEFORE parsing JSON)
import hashlib, hmac, json

@app.post("/webhooks")
async def webhook(request: Request, x_signature: str = Header(default="")):
    raw = await request.body()
    expected = hmac.new(b"secret", raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")
    payload = json.loads(raw)
    return {"ok": True}
```

**Common Python gotchas to remember:**
- `async def` blocks the event loop if you run sync I/O (`requests`, `time.sleep`, sync `psycopg2`) inside it! Use plain `def` (FastAPI runs it in a threadpool) or true async clients (`httpx`, `asyncpg`).
- Never use mutable default args (`def f(items=[]):` -> use `items: list | None = None`).
- Use `hmac.compare_digest` (constant-time) for secrets/signatures to avoid timing attacks.

---

## 2. Pytest + FastAPI TestClient

```python
from fastapi.testclient import TestClient
import pytest
from app import app, reset_state

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean():
    reset_state()

def test_cross_tenant_blocked():
    res = client.post(
        "/workers/w-1/credentials",
        headers={"X-Tenant-Id": "tenant-b"},
        json={"kind": "police_check", "issued_at": "2026-01-01", "expires_at": "2027-01-01"},
    )
    assert res.status_code == 404
```

---

## 3. RabbitMQ / Firebase → AWS Serverless Mental Map

| What You Know | AWS Equivalent | Key Detail to Mention |
|---|---|---|
| **RabbitMQ Queue** | **SQS** (Standard or FIFO) | Decouples bursts; Standard = at-least-once (must be idempotent!) |
| **RabbitMQ Exchange (fan-out)** | **SNS** / **EventBridge** | 1 event → multiple independent consumers (email, HRIS sync, audit) |
| **RabbitMQ Dead-Letter Exchange** | **SQS DLQ** | Failed msgs after `maxReceiveCount` → alert + inspect + replay |
| **RabbitMQ Ack / Nack** | **Visibility timeout / `batchItemFailures`** | Return failed `itemIdentifier`s so only failed messages retry |
| **Firebase Cloud Function** | **AWS Lambda** | Stateless, short-lived (max 15m), watch cold starts & DB pooling |
| **Firestore `onWrite`** | **DynamoDB Streams** / **EventBridge** | External Postgres doesn't auto-trigger → use Outbox pattern or CDC |
| **PgBouncer** | **RDS Proxy** | Prevents Lambda spikes from exhausting Postgres connections |
| **Cloud Storage** | **S3 + KMS + Presigned URLs** | Keep bucket private; short TTL (1–5m) URLs for passport/PDF upload |

### Minimal AWS Lambda Handler (SQS Batch with Partial Failure)
```python
import json

def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            body = json.loads(record["body"])
            process_message(body)
        except Exception:
            # Don't log raw PII from `body`! Log only record["messageId"] + error type.
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}
```

### AWS Lambda (API Gateway HTTP API)
```python
def handler(event, context):
    tenant_id = event["requestContext"]["authorizer"]["jwt"]["claims"]["custom:tenant_id"]
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"tenant_id": tenant_id}),
    }
```

---

## 4. Concurrency & SQL Quick Lines

- **Idempotency table:** `CREATE TABLE processed_events (event_id TEXT PRIMARY KEY, processed_at TIMESTAMPTZ DEFAULT NOW());`
- **Pessimistic lock (Postgres/MySQL):** `SELECT * FROM credentials WHERE id = $1 FOR UPDATE;` (inside `BEGIN ... COMMIT`).
- **Optimistic lock:** `UPDATE credentials SET status = $1, version = version + 1 WHERE id = $2 AND version = $3;` → if 0 rows affected, return `409 Conflict`.
- **DynamoDB conditional write:** `ConditionExpression="attribute_not_exists(event_id)"` or `"#v = :expected"`.
- **DynamoDB key rule:** Pick a high-cardinality Partition Key (e.g., `TENANT#<id>#WORKER#<id>`) to avoid hot partitions.

---

## 5. React + TypeScript Quick Patterns

```tsx
// Debounced value hook (super clean in live coding)
function useDebounce<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = window.setTimeout(() => setDebounced(value), delayMs);
    return () => window.clearTimeout(id);
  }, [value, delayMs]);
  return debounced;
}

// Fetch with AbortController (prevents race condition when typing fast)
useEffect(() => {
  const controller = new AbortController();
  setLoading(true);
  fetch(url, { signal: controller.signal, headers })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
    .then(setData)
    .catch((err) => {
      if (err.name !== "AbortError") setError(err.message);
    })
    .finally(() => setLoading(false));
  return () => controller.abort();
}, [url]);
```
