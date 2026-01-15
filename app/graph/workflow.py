from __future__ import annotations

import logging
from typing import Any, Dict, List, TypedDict

from langgraph.graph import END, StateGraph

from app.analyzers.gemini import GeminiClient
from app.analyzers import rule_based
from app.clients.loki import LokiClient
from app.clients.prometheus import PrometheusClient
from app.models.alertmanager import AlertmanagerWebhook
from app.models.incident import Incident, IncidentReport
from app.notifications.slack import SlackNotifier
from app.remediators.k8s_stub import K8sRemediator
from app.store.store_base import IncidentStore
from app.utils.ids import generate_incident_id
from app.utils.time import utc_now

logger = logging.getLogger(__name__)


class WorkflowState(TypedDict, total=False):
    alert_raw: Dict[str, Any]
    incident: Dict[str, Any]
    context: Dict[str, Any]
    metrics_summary: Dict[str, Any]
    logs_excerpt: List[Dict[str, Any]]
    rule_analysis_result: Dict[str, Any]
    final_report: Dict[str, Any]
    final_report_text: str
    flags: Dict[str, Any]


class WorkflowDeps(TypedDict):
    prom: PrometheusClient
    loki: LokiClient
    gemini: GeminiClient
    store: IncidentStore
    slack: SlackNotifier
    remediator: K8sRemediator
    enable_gemini: bool
    dry_run: bool
    enable_remediation: bool


def build_workflow(deps: WorkflowDeps):
    """Create LangGraph workflow for the AI SRE Agent."""
    graph = StateGraph(WorkflowState)

    async def normalize_alert(state: WorkflowState) -> WorkflowState:
        payload = AlertmanagerWebhook.model_validate(state["alert_raw"])
        first_alert = payload.alerts[0] if payload.alerts else None
        labels = payload.commonLabels or (first_alert.labels if first_alert else {})
        annotations = payload.commonAnnotations or (first_alert.annotations if first_alert else {})
        context = {**labels, **annotations}
        incident = {
            "alertname": labels.get("alertname", "unknown"),
            "severity": labels.get("severity", "unknown"),
            "summary": annotations.get("summary") or annotations.get("description"),
        }
        return {"incident": incident, "context": context, "flags": {"need_llm": False, "dry_run": deps["dry_run"], "enable_remediation": deps["enable_remediation"]}}

    async def rule_analyze(state: WorkflowState) -> WorkflowState:
        analysis = rule_based.analyze(state.get("alert_raw", {}))
        flags = {**state.get("flags", {}), "need_llm": analysis.get("need_llm", False)}
        return {"rule_analysis_result": analysis, "flags": flags}

    async def collect_metrics(state: WorkflowState) -> WorkflowState:
        alertname = state.get("context", {}).get("alertname", "")
        query = f"ALERTS{{alertname='{alertname}'}}"
        try:
            data = await deps["prom"].query(query=query)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Metrics collection failed: %s", exc)
            data = {"error": str(exc)}
        return {"metrics_summary": data}

    async def collect_logs(state: WorkflowState) -> WorkflowState:
        pod = state.get("context", {}).get("pod") or state.get("context", {}).get("instance", "")
        query = f'{{pod="{pod}"}}' if pod else "{job=~'.+'}"
        try:
            data = await deps["loki"].query_range(query=query, start="0", end="now")
            streams = data.get("data", {}).get("result", [])
            excerpt = streams[:3]
        except Exception as exc:  # noqa: BLE001
            logger.warning("Log collection failed: %s", exc)
            excerpt = [{"error": str(exc)}]
        return {"logs_excerpt": excerpt}

    async def decide_llm(state: WorkflowState) -> WorkflowState:
        flags = state.get("flags", {})
        flags["need_llm"] = bool(flags.get("need_llm") and deps["enable_gemini"] and deps["gemini"].available())
        return {"flags": flags}

    async def gemini_summarize(state: WorkflowState) -> WorkflowState:
        if not state.get("flags", {}).get("need_llm"):
            return {}
        facts = {
            "incident": state.get("incident"),
            "analysis": state.get("rule_analysis_result"),
            "metrics": state.get("metrics_summary"),
            "logs": state.get("logs_excerpt"),
        }
        result = await deps["gemini"].summarize(facts=facts)
        return {"final_report": {"summary": result.get("summary", ""), "details": facts, "recommendations": [], "remediation": []}}

    async def build_report(state: WorkflowState) -> WorkflowState:
        base_report = state.get("final_report") or {}
        analysis = state.get("rule_analysis_result", {})
        recommendations = analysis.get("suggested_actions", [])
        if not base_report:
            summary = state.get("incident", {}).get("summary") or f"Incident: {state.get('incident', {}).get('alertname')}"
            base_report = {"summary": summary, "details": analysis, "recommendations": recommendations, "remediation": []}
        else:
            base_report.setdefault("recommendations", recommendations)
        base_report.setdefault("remediation", [])
        report_text = f"{base_report.get('summary')}\nActions: {', '.join(base_report.get('recommendations', []))}"
        return {"final_report": base_report, "final_report_text": report_text}

    async def persist_history(state: WorkflowState) -> WorkflowState:
        incident_id = generate_incident_id()
        incident = Incident(
            id=incident_id,
            created_at=utc_now(),
            alert_raw=state.get("alert_raw", {}),
            incident=state.get("incident", {}),
            context=state.get("context", {}),
            metrics_summary=state.get("metrics_summary", {}),
            logs_excerpt=state.get("logs_excerpt", []),
            rule_analysis_result=state.get("rule_analysis_result", {}),
            final_report=IncidentReport(**state.get("final_report", {})),
            final_report_text=state.get("final_report_text", ""),
            flags=state.get("flags", {}),
        )
        await deps["store"].save(incident)
        return {"incident": {**state.get("incident", {}), "id": incident_id}}

    async def notify_slack(state: WorkflowState) -> WorkflowState:
        if not deps["slack"].enabled():
            return {}
        payload = {
            "text": f"[{state.get('context', {}).get('severity', 'unknown')}] {state.get('final_report_text', '')}",
        }
        await deps["slack"].send(payload)
        return {}

    async def remediate(state: WorkflowState) -> WorkflowState:
        actions = state.get("rule_analysis_result", {}).get("suggested_actions", [])
        executed = await deps["remediator"].remediate(actions)
        report = state.get("final_report", {})
        report.setdefault("remediation", []).extend(executed)
        return {"final_report": report}

    graph.add_node("normalize_alert", normalize_alert)
    graph.add_node("collect_metrics", collect_metrics)
    graph.add_node("collect_logs", collect_logs)
    graph.add_node("rule_analyze", rule_analyze)
    graph.add_node("decide_llm", decide_llm)
    graph.add_node("gemini_summarize", gemini_summarize)
    graph.add_node("build_report", build_report)
    graph.add_node("persist_history", persist_history)
    graph.add_node("notify_slack", notify_slack)
    graph.add_node("remediate", remediate)

    graph.set_entry_point("normalize_alert")
    graph.add_edge("normalize_alert", "rule_analyze")
    graph.add_edge("rule_analyze", "collect_metrics")
    graph.add_edge("collect_metrics", "collect_logs")
    graph.add_edge("collect_logs", "decide_llm")
    graph.add_edge("decide_llm", "gemini_summarize")
    graph.add_edge("gemini_summarize", "build_report")
    graph.add_edge("build_report", "persist_history")
    graph.add_edge("persist_history", "notify_slack")
    graph.add_edge("notify_slack", "remediate")
    graph.add_edge("remediate", END)

    return graph.compile()
