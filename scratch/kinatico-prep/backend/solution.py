"""
REFERENCE SOLUTION — Worker Credential Compliance Checker
In production: replace the in-memory dicts + threading.Lock with PostgreSQL
transactions (`SELECT ... FOR UPDATE` or optimistic locking `version`) and
an async queue (SQS / RabbitMQ) for webhook processing.
"""

from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
import json
from threading import Lock
from typing import Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator

WEBHOOK_SECRET = b"local-dev-webhook-secret"
EXPIRING_SOON_DAYS = 30

app = FastAPI(title="Kinatico Prep API (Solution)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ComplianceStatus = Literal["compliant", "expiring_soon", "expired", "missing"]
CredentialStatus = Literal["pending", "verified", "failed"]

_LOCK = Lock()
WORKERS: dict[str, dict] = {}
CREDENTIALS: dict[str, dict] = {}
AUDIT_LOGS: list[dict] = []
IDEMPOTENCY_KEYS: dict[tuple[str, str], str] = {}
PROCESSED_EVENTS: set[str] = set()


def reset_state() -> None:
    today = date.today()
    with _LOCK:
        WORKERS.clear()
        CREDENTIALS.clear()
        AUDIT_LOGS.clear()
        IDEMPOTENCY_KEYS.clear()
        PROCESSED_EVENTS.clear()

        WORKERS.update(
            {
                "w-1": {"id": "w-1", "tenant_id": "tenant-a", "name": "Alice Nguyen", "role": "Site Engineer"},
                "w-2": {"id": "w-2", "tenant_id": "tenant-a", "name": "Budi Santoso", "role": "Safety Officer"},
                "w-3": {"id": "w-3", "tenant_id": "tenant-a", "name": "Liam Carter", "role": "Technician"},
                "w-4": {"id": "w-4", "tenant_id": "tenant-b", "name": "Secret Tenant B", "role": "Contractor"},
            }
        )
        CREDENTIALS.update(
            {
                "c-1": {
                    "id": "c-1",
                    "worker_id": "w-1",
                    "tenant_id": "tenant-a",
                    "kind": "police_check",
                    "issued_at": today - timedelta(days=100),
                    "expires_at": today + timedelta(days=265),
                    "status": "verified",
                    "manual_override": False,
                },
                "c-2": {
                    "id": "c-2",
                    "worker_id": "w-2",
                    "tenant_id": "tenant-a",
                    "kind": "working_rights",
                    "issued_at": today - timedelta(days=350),
                    "expires_at": today + timedelta(days=15),
                    "status": "verified",
                    "manual_override": False,
                },
            }
        )


reset_state()


class AuthContext(BaseModel):
    tenant_id: str
    user_id: str


class CredentialCreate(BaseModel):
    kind: str = Field(min_length=2, max_length=64)
    issued_at: date
    expires_at: date

    @model_validator(mode="after")
    def validate_dates(self) -> "CredentialCreate":
        if self.expires_at <= self.issued_at:
            raise ValueError("expires_at must be after issued_at")
        return self


class WebhookPayload(BaseModel):
    event_id: str = Field(min_length=1, max_length=128)
    credential_id: str = Field(min_length=1, max_length=128)
    status: Literal["verified", "failed"]


def get_auth(
    x_tenant_id: str | None = Header(default=None),
    x_user_id: str | None = Header(default="anonymous"),
) -> AuthContext:
    # In production, read tenant_id & sub from verified JWT claims only.
    if not x_tenant_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-Tenant-Id")
    return AuthContext(tenant_id=x_tenant_id, user_id=x_user_id or "anonymous")


def compute_compliance_status(creds: list[dict], today: date | None = None) -> ComplianceStatus:
    if not creds:
        return "missing"
    ref = today or date.today()
    if any(c["status"] == "failed" or c["expires_at"] < ref for c in creds):
        return "expired"
    cutoff = ref + timedelta(days=EXPIRING_SOON_DAYS)
    if any(c["expires_at"] <= cutoff for c in creds):
        return "expiring_soon"
    return "compliant"


def serialize_credential(cred: dict) -> dict:
    return {
        "id": cred["id"],
        "worker_id": cred["worker_id"],
        "kind": cred["kind"],
        "issued_at": cred["issued_at"].isoformat(),
        "expires_at": cred["expires_at"].isoformat(),
        "status": cred["status"],
        "manual_override": cred["manual_override"],
    }


def append_audit(
    *,
    tenant_id: str,
    actor_type: str,
    actor_id: str,
    action: str,
    credential_id: str,
    before: str | None,
    after: str | None,
) -> None:
    AUDIT_LOGS.append(
        {
            "id": str(uuid4()),
            "tenant_id": tenant_id,
            "actor_type": actor_type,
            "actor_id": actor_id,
            "action": action,
            "credential_id": credential_id,
            "before": before,
            "after": after,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/workers")
def list_workers(
    compliance_status: ComplianceStatus | None = Query(default=None, alias="status"),
    search: str = Query(default=""),
    limit: int = Query(default=20, ge=1, le=100),
    auth: AuthContext = Depends(get_auth),
) -> dict:
    needle = search.strip().lower()
    results: list[dict] = []

    with _LOCK:
        for worker in WORKERS.values():
            if worker["tenant_id"] != auth.tenant_id:
                continue
            if needle and needle not in worker["name"].lower():
                continue

            worker_creds = [
                c
                for c in CREDENTIALS.values()
                if c["worker_id"] == worker["id"] and c["tenant_id"] == auth.tenant_id
            ]
            computed = compute_compliance_status(worker_creds)
            if compliance_status and computed != compliance_status:
                continue

            results.append(
                {
                    "id": worker["id"],
                    "name": worker["name"],
                    "role": worker["role"],
                    "compliance_status": computed,
                    "credentials_count": len(worker_creds),
                    "credentials": [serialize_credential(c) for c in worker_creds],
                }
            )
            if len(results) >= limit:
                break

    return {"workers": results, "count": len(results)}


@app.post("/workers/{worker_id}/credentials", status_code=status.HTTP_201_CREATED)
def add_credential(
    worker_id: str,
    payload: CredentialCreate,
    idempotency_key: str | None = Header(default=None),
    auth: AuthContext = Depends(get_auth),
) -> dict:
    with _LOCK:
        worker = WORKERS.get(worker_id)
        # Return 404 (not 403) so callers cannot probe IDs belonging to another tenant.
        if not worker or worker["tenant_id"] != auth.tenant_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Worker not found")

        if idempotency_key:
            cache_key = (auth.tenant_id, idempotency_key)
            existing_id = IDEMPOTENCY_KEYS.get(cache_key)
            if existing_id and existing_id in CREDENTIALS:
                return serialize_credential(CREDENTIALS[existing_id])

        cred_id = f"c-{uuid4().hex[:8]}"
        cred = {
            "id": cred_id,
            "worker_id": worker_id,
            "tenant_id": auth.tenant_id,
            "kind": payload.kind,
            "issued_at": payload.issued_at,
            "expires_at": payload.expires_at,
            "status": "pending",
            "manual_override": False,
        }
        CREDENTIALS[cred_id] = cred
        if idempotency_key:
            IDEMPOTENCY_KEYS[(auth.tenant_id, idempotency_key)] = cred_id

        append_audit(
            tenant_id=auth.tenant_id,
            actor_type="user",
            actor_id=auth.user_id,
            action="credential_created",
            credential_id=cred_id,
            before=None,
            after="pending",
        )
        return serialize_credential(cred)


@app.post("/webhooks/check-result")
async def check_result_webhook(
    request: Request,
    x_signature: str = Header(default=""),
) -> dict:
    raw_body = await request.body()
    expected = hmac.new(WEBHOOK_SECRET, raw_body, hashlib.sha256).hexdigest()
    if not x_signature or not hmac.compare_digest(expected, x_signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")

    try:
        payload = WebhookPayload.model_validate(json.loads(raw_body))
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid payload")

    with _LOCK:
        if payload.event_id in PROCESSED_EVENTS:
            return {"status": "duplicate"}

        cred = CREDENTIALS.get(payload.credential_id)
        if not cred:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credential not found")

        PROCESSED_EVENTS.add(payload.event_id)

        if cred["manual_override"]:
            append_audit(
                tenant_id=cred["tenant_id"],
                actor_type="webhook",
                actor_id=payload.event_id,
                action="webhook_ignored_manual_override",
                credential_id=cred["id"],
                before=cred["status"],
                after=payload.status,
            )
            return {"status": "ignored_manual_override"}

        before = cred["status"]
        cred["status"] = payload.status
        append_audit(
            tenant_id=cred["tenant_id"],
            actor_type="webhook",
            actor_id=payload.event_id,
            action="credential_status_updated",
            credential_id=cred["id"],
            before=before,
            after=payload.status,
        )
        return {"status": "processed"}


@app.get("/audit-logs")
def get_audit_logs(auth: AuthContext = Depends(get_auth)) -> dict:
    with _LOCK:
        logs = [log for log in AUDIT_LOGS if log["tenant_id"] == auth.tenant_id]
    return {"audit_logs": logs}
