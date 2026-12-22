export type ComplianceStatus = "compliant" | "expiring_soon" | "expired" | "missing";

export interface Credential {
  id: string;
  worker_id: string;
  kind: string;
  issued_at: string;
  expires_at: string;
  status: "pending" | "verified" | "failed";
  manual_override: boolean;
}

export interface Worker {
  id: string;
  name: string;
  role: string;
  compliance_status: ComplianceStatus;
  credentials_count: number;
  credentials: Credential[];
}
