import { useEffect, useMemo, useState } from "react";
import { fetchIncident, fetchIncidents, type Incident } from "./api";

function severityPill(sev?: string) {
  const s = (sev || "info").toLowerCase();
  return `pill ${s}`;
}

export default function App() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [selectedId, setSelectedId] = useState<string | undefined>(undefined);
  const [selected, setSelected] = useState<Incident | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const items = await fetchIncidents();
        setIncidents(items);
        if (items.length && !selectedId) {
          setSelectedId(items[0].id);
        }
      } catch (e) {
        setError((e as Error).message);
      }
    })();
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    setError(null);
    fetchIncident(selectedId)
      .then((data) => setSelected(data))
      .catch((e) => setError((e as Error).message))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const reportText = useMemo(() => selected?.final_report_text || selected?.final_report?.summary || "", [selected]);

  return (
    <div className="app">
      <div className="header">
        <div>
          <h2>AI SRE Agent</h2>
          <p>Alertmanager → Prometheus/Loki → Rule 분석 → 리포트</p>
        </div>
      </div>

      {error && <div className="card" style={{ borderColor: "#f97316" }}>Error: {error}</div>}

      <div className="grid">
        <div className="card">
          <h3>Incidents</h3>
          <ul className="list">
            {incidents.map((i) => (
              <li key={i.id}>
                <button onClick={() => setSelectedId(i.id!)} style={{ borderColor: i.id === selectedId ? "#6366f1" : undefined }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <div>{i.incident?.["alertname"] as string || "unknown"}</div>
                    <span className={severityPill(i.incident?.["severity"] as string)}>{(i.incident?.["severity"] as string) || "info"}</span>
                  </div>
                  <div style={{ fontSize: 13, color: "#475569" }}>{(i.incident?.["summary"] as string) || i.final_report_text}</div>
                </button>
              </li>
            ))}
            {!incidents.length && <div>인시던트가 없습니다.</div>}
          </ul>
        </div>

        <div className="card">
          <h3>Detail</h3>
          {loading && <div>Loading...</div>}
          {!loading && selected && (
            <>
              <div className="section">
                <h4>Summary</h4>
                <div>{reportText || "요약 없음"}</div>
              </div>
              <div className="section">
                <h4>추천 조치</h4>
                <ul>
                  {(selected.final_report?.recommendations || []).map((r, idx) => (
                    <li key={idx}>{r}</li>
                  ))}
                  {!(selected.final_report?.recommendations || []).length && <li>없음</li>}
                </ul>
              </div>
              <div className="section">
                <h4>Remediation</h4>
                <ul>
                  {(selected.final_report?.remediation || []).map((r, idx) => (
                    <li key={idx}>{r}</li>
                  ))}
                  {!(selected.final_report?.remediation || []).length && <li>없음</li>}
                </ul>
              </div>
              <div className="section">
                <h4>분석 결과</h4>
                <pre>{JSON.stringify(selected.rule_analysis_result, null, 2)}</pre>
              </div>
              <div className="section">
                <h4>Metrics</h4>
                <pre>{JSON.stringify(selected.metrics_summary, null, 2)}</pre>
              </div>
              <div className="section">
                <h4>Logs</h4>
                <pre>{JSON.stringify(selected.logs_excerpt, null, 2)}</pre>
              </div>
            </>
          )}
          {!loading && !selected && <div>인시던트를 선택하세요.</div>}
        </div>
      </div>
    </div>
  );
}
