"""
STARTER FILE — Worker Credential Compliance Checker
Implement the 3 TODO endpoints described in ../README.md.
Compare with `solution.py` when finished.
"""

from datetime import date, timedelta
from typing import Literal
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

WEBHOOK_SECRET = b"local-dev-webhook-secret"

app = FastAPI(title="Kinatico Prep API (Starter)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ComplianceStatus = Literal["compliant", "expiring_soon", "expired", "missing"]
CredentialStatus = Literal["pending", "verified", "failed"]


# --- In-memory store (replace with PostgreSQL / DynamoDB in production) ---
WORKERS: dict[str, dict] = {}
CREDENTIALS: dict[str, dict] = {}
AUDIT_LOGS: list[dict] = []
IDEMPOTENCY_KEYS: dict[tuple[str, str], str] = {}
PROCESSED_EVENTS: set[str] = set()


def reset_state() -> None:
    today = date.today()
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


def get_auth(
    x_tenant_id: str | None = Header(default=None),
    x_user_id: str | None = Header(default="anonymous"),
) -> AuthContext:
    # In production, extract exclusively from a verified JWT (Cognito / OIDC).
    if not x_tenant_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-Tenant-Id")
    return AuthContext(tenant_id=x_tenant_id, user_id=x_user_id or "anonymous")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


# TODO 1: GET /workers?status=&search=&limit=20
@app.get("/workers")
def list_workers(
    compliance_status: ComplianceStatus | None = Query(default=None, alias="status"),
    search: str = Query(default=""),
    limit: int = Query(default=20, ge=1, le=100),
    auth: AuthContext = Depends(get_auth),
) -> dict:
    raise HTTPException(status_code=501, detail="TODO: implement GET /workers")


# TODO 2: POST /workers/{worker_id}/credentials
@app.post("/workers/{worker_id}/credentials", status_code=status.HTTP_201_CREATED)
async def add_credential(
    worker_id: str,
    request: Request,
    idempotency_key: str | None = Header(default=None),
    auth: AuthContext = Depends(get_auth),
) -> dict:
    raise HTTPException(status_code=501, detail="TODO: implement POST /workers/{worker_id}/credentials")


# TODO 3: POST /webhooks/check-result
@app.post("/webhooks/check-result")
async def check_result_webhook(
    request: Request,
    x_signature: str = Header(default=""),
) -> dict:
    raise HTTPException(status_code=501, detail="TODO: implement POST /webhooks/check-result")
