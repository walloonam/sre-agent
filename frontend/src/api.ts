const API_BASE = import.meta.env.VITE_API_BASE || "";

export type Incident = {
  id?: string;
  incident: Record<string, unknown>;
  final_report_text?: string;
  final_report?: {
    summary?: string;
    recommendations?: string[];
    remediation?: string[];
  };
  rule_analysis_result?: Record<string, unknown>;
  metrics_summary?: Record<string, unknown>;
  logs_excerpt?: unknown[];
};

export async function fetchIncidents(): Promise<Incident[]> {
  const res = await fetch(`${API_BASE}/incidents`);
  if (!res.ok) throw new Error("Failed to load incidents");
  const data = await res.json();
  return data.items || [];
}

export async function fetchIncident(id: string): Promise<Incident> {
  const res = await fetch(`${API_BASE}/incidents/${id}`);
  if (!res.ok) throw new Error("Failed to load incident");
  return res.json();
}
