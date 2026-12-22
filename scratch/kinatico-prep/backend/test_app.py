"""
Run against your starter:
    pytest -v
Run against the reference solution:
    TARGET_MODULE=solution pytest -v
"""

import hashlib
import hmac
import importlib
import json
import os
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

mod = importlib.import_module(os.getenv("TARGET_MODULE", "app"))
client = TestClient(mod.app)


@pytest.fixture(autouse=True)
def reset():
    mod.reset_state()


def sign(body: bytes) -> str:
    return hmac.new(mod.WEBHOOK_SECRET, body, hashlib.sha256).hexdigest()


def test_list_workers_scoped_to_tenant_and_filtered():
    res = client.get("/workers", headers={"X-Tenant-Id": "tenant-a"})
    assert res.status_code == 200
    names = [w["name"] for w in res.json()["workers"]]
    assert "Secret Tenant B" not in names
    assert len(names) == 3

    expiring = client.get("/workers?status=expiring_soon", headers={"X-Tenant-Id": "tenant-a"})
    assert expiring.status_code == 200
    assert [w["id"] for w in expiring.json()["workers"]] == ["w-2"]


def test_add_credential_validates_dates_and_blocks_cross_tenant():
    today = date.today()
    bad_dates = client.post(
        "/workers/w-1/credentials",
        headers={"X-Tenant-Id": "tenant-a", "X-User-Id": "admin-1"},
        json={
            "kind": "first_aid",
            "issued_at": today.isoformat(),
            "expires_at": (today - timedelta(days=1)).isoformat(),
        },
    )
    assert bad_dates.status_code == 422

    cross_tenant = client.post(
        "/workers/w-4/credentials",
        headers={"X-Tenant-Id": "tenant-a", "X-User-Id": "admin-1"},
        json={
            "kind": "first_aid",
            "issued_at": today.isoformat(),
            "expires_at": (today + timedelta(days=365)).isoformat(),
        },
    )
    assert cross_tenant.status_code == 404


def test_add_credential_idempotency():
    today = date.today()
    payload = {
        "kind": "first_aid",
        "issued_at": today.isoformat(),
        "expires_at": (today + timedelta(days=180)).isoformat(),
    }
    headers = {
        "X-Tenant-Id": "tenant-a",
        "X-User-Id": "admin-1",
        "Idempotency-Key": "req-123",
    }
    r1 = client.post("/workers/w-3/credentials", headers=headers, json=payload)
    r2 = client.post("/workers/w-3/credentials", headers=headers, json=payload)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]


def test_webhook_requires_signature_and_is_idempotent():
    body = json.dumps(
        {"event_id": "evt-1", "credential_id": "c-1", "status": "failed"}
    ).encode()

    bad = client.post("/webhooks/check-result", content=body, headers={"X-Signature": "wrong"})
    assert bad.status_code == 401

    good1 = client.post("/webhooks/check-result", content=body, headers={"X-Signature": sign(body)})
    assert good1.status_code == 200
    assert good1.json()["status"] == "processed"

    good2 = client.post("/webhooks/check-result", content=body, headers={"X-Signature": sign(body)})
    assert good2.status_code == 200
    assert good2.json()["status"] == "duplicate"
