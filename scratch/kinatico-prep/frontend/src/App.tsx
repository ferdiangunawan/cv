/**
 * STARTER FILE — Worker Compliance Dashboard
 * Follow the brief in ../README.md. Compare with App.solution.tsx when done.
 */
import { useState } from "react";
import type { ComplianceStatus } from "./types";

export const API_BASE = "http://localhost:8000";
export const AUTH_HEADERS = {
  "X-Tenant-Id": "tenant-a",
  "X-User-Id": "admin-1",
};

export default function App() {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<"" | ComplianceStatus>("");

  // TODO 1: Debounce `search` (300ms) and fetch GET /workers with AbortController.
  // TODO 2: Render loading, error, and empty states cleanly.
  // TODO 3: Render a table with Name, Role, Credentials count, and Status badge.
  // TODO 4: Add a form to POST /workers/{worker_id}/credentials (with Idempotency-Key) and refresh.

  return (
    <main style={{ maxWidth: 860, margin: "2rem auto", fontFamily: "system-ui, sans-serif", padding: "0 1rem" }}>
      <h1>Worker Compliance (Starter)</h1>
      <div style={{ display: "flex", gap: 12, marginBottom: 16 }}>
        <input
          placeholder="Search worker..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as "" | ComplianceStatus)}
        >
          <option value="">All statuses</option>
          <option value="compliant">Compliant</option>
          <option value="expiring_soon">Expiring Soon</option>
          <option value="expired">Expired</option>
          <option value="missing">Missing</option>
        </select>
      </div>
      <p>TODO: Connect to {API_BASE}/workers and build the dashboard.</p>
    </main>
  );
}
