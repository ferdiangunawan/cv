/**
 * REFERENCE SOLUTION — Worker Compliance Dashboard
 * To preview, temporarily change `./App` to `./App.solution` in src/main.tsx.
 */
import { type FormEvent, useEffect, useState } from "react";
import type { ComplianceStatus, Worker } from "./types";

const API_BASE = "http://localhost:8000";
const AUTH_HEADERS = {
  "X-Tenant-Id": "tenant-a",
  "X-User-Id": "admin-1",
};

const BADGE_COLORS: Record<ComplianceStatus, string> = {
  compliant: "#166534",
  expiring_soon: "#92400e",
  expired: "#991b1b",
  missing: "#475569",
};

function useDebounce<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = window.setTimeout(() => setDebounced(value), delayMs);
    return () => window.clearTimeout(id);
  }, [value, delayMs]);
  return debounced;
}

export default function App() {
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<"" | ComplianceStatus>("");
  const [refreshTick, setRefreshTick] = useState(0);

  const [workerId, setWorkerId] = useState("w-3");
  const [kind, setKind] = useState("police_check");
  const [issuedAt, setIssuedAt] = useState("2026-01-01");
  const [expiresAt, setExpiresAt] = useState("2027-01-01");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const debouncedSearch = useDebounce(search, 300);

  useEffect(() => {
    const controller = new AbortController();
    const params = new URLSearchParams();
    if (debouncedSearch.trim()) params.set("search", debouncedSearch.trim());
    if (statusFilter) params.set("status", statusFilter);

    setLoading(true);
    setError(null);

    fetch(`${API_BASE}/workers?${params.toString()}`, {
      headers: AUTH_HEADERS,
      signal: controller.signal,
    })
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => setWorkers(data.workers ?? []))
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to load workers");
      })
      .finally(() => setLoading(false));

    return () => controller.abort();
  }, [debouncedSearch, statusFilter, refreshTick]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    if (expiresAt <= issuedAt) {
      setFormError("Expiry date must be after issue date.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await fetch(`${API_BASE}/workers/${workerId}/credentials`, {
        method: "POST",
        headers: {
          ...AUTH_HEADERS,
          "Content-Type": "application/json",
          "Idempotency-Key": crypto.randomUUID(),
        },
        body: JSON.stringify({ kind, issued_at: issuedAt, expires_at: expiresAt }),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail ?? `HTTP ${res.status}`);
      }
      setRefreshTick((t) => t + 1);
    } catch (err: unknown) {
      setFormError(err instanceof Error ? err.message : "Failed to add credential");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main style={{ maxWidth: 860, margin: "2rem auto", fontFamily: "system-ui, sans-serif", padding: "0 1rem" }}>
      <h1>Worker Compliance</h1>

      <div style={{ display: "flex", gap: 12, marginBottom: 16 }}>
        <input
          placeholder="Search worker..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ flex: 1, padding: 8 }}
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as "" | ComplianceStatus)}
          style={{ padding: 8 }}
        >
          <option value="">All statuses</option>
          <option value="compliant">Compliant</option>
          <option value="expiring_soon">Expiring Soon</option>
          <option value="expired">Expired</option>
          <option value="missing">Missing</option>
        </select>
      </div>

      {loading && <p>Loading workers...</p>}
      {error && <p style={{ color: "#991b1b" }}>Error: {error}</p>}
      {!loading && !error && workers.length === 0 && <p>No workers match your filters.</p>}

      {!loading && !error && workers.length > 0 && (
        <table style={{ width: "100%", borderCollapse: "collapse", marginBottom: 24 }}>
          <thead>
            <tr style={{ textAlign: "left", borderBottom: "1px solid #cbd5e1" }}>
              <th style={{ padding: 8 }}>Name</th>
              <th style={{ padding: 8 }}>Role</th>
              <th style={{ padding: 8 }}>Credentials</th>
              <th style={{ padding: 8 }}>Status</th>
            </tr>
          </thead>
          <tbody>
            {workers.map((w) => (
              <tr key={w.id} style={{ borderBottom: "1px solid #e2e8f0" }}>
                <td style={{ padding: 8 }}>{w.name}</td>
                <td style={{ padding: 8 }}>{w.role}</td>
                <td style={{ padding: 8 }}>{w.credentials_count}</td>
                <td style={{ padding: 8 }}>
                  <span
                    style={{
                      color: "#fff",
                      background: BADGE_COLORS[w.compliance_status],
                      padding: "2px 8px",
                      borderRadius: 12,
                      fontSize: 12,
                    }}
                  >
                    {w.compliance_status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <form onSubmit={handleSubmit} style={{ display: "grid", gap: 8, maxWidth: 420 }}>
        <h2>Add Credential</h2>
        <select value={workerId} onChange={(e) => setWorkerId(e.target.value)} style={{ padding: 8 }}>
          {workers.map((w) => (
            <option key={w.id} value={w.id}>
              {w.name} ({w.id})
            </option>
          ))}
        </select>
        <input value={kind} onChange={(e) => setKind(e.target.value)} placeholder="Kind (e.g. police_check)" required style={{ padding: 8 }} />
        <input type="date" value={issuedAt} onChange={(e) => setIssuedAt(e.target.value)} required style={{ padding: 8 }} />
        <input type="date" value={expiresAt} onChange={(e) => setExpiresAt(e.target.value)} required style={{ padding: 8 }} />
        {formError && <p style={{ color: "#991b1b", margin: 0 }}>{formError}</p>}
        <button type="submit" disabled={submitting || workers.length === 0} style={{ padding: 10 }}>
          {submitting ? "Saving..." : "Add Credential"}
        </button>
      </form>
    </main>
  );
}
