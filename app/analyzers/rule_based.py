from __future__ import annotations

from typing import Any, Dict, List

KNOWN_RULES = {
    "OOMKilled": {
        "possible_causes": ["Container terminated due to memory limits", "Memory leak or spike"],
        "queries": [
            'sum by(pod) (kube_pod_container_status_last_terminated_reason{reason="OOMKilled"})',
            "container_memory_working_set_bytes",
        ],
        "actions": ["Check pod memory limits", "Consider increasing memory request/limit"],
    },
    "KubePodCrashLooping": {
        "possible_causes": ["Application crash on startup", "Config/secret missing", "Dependency unavailable"],
        "queries": ["sum by(pod) (kube_pod_container_status_restarts_total)", "kube_pod_container_status_waiting_reason"],
        "actions": ["Inspect pod logs", "Validate config/secret mounts", "Redeploy if fixed"],
    },
    "HighErrorRate": {
        "possible_causes": ["Upstream dependency failure", "Recent deploy regression", "Resource saturation"],
        "queries": [
            'sum by(service) (rate(http_requests_total{status=~"5.."}[5m]))',
            'sum by(service) (rate(grpc_server_handled_total{grpc_code!="OK"}[5m]))',
        ],
        "actions": ["Check recent deploys", "Roll back if needed", "Scale out if overloaded"],
    },
    "HighLatency": {
        "possible_causes": ["Resource constraints", "Downstream slowness", "GC pressure"],
        "queries": ['histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))'],
        "actions": ["Profile slow handlers", "Scale bottleneck components", "Verify downstream SLIs"],
    },
    "NodeDiskPressure": {
        "possible_causes": ["Disk space shortage", "Log volume spike", "Image cache growth"],
        "queries": ["kube_node_status_condition{condition='DiskPressure'}", "node_filesystem_avail_bytes"],
        "actions": ["Prune images/logs", "Expand node disk", "Evict non-critical pods"],
    },
}


def analyze(alert_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Rule-based analysis on alert labels/annotations."""
    labels = alert_payload.get("labels", {})
    alertname = labels.get("alertname") or alert_payload.get("commonLabels", {}).get("alertname")
    matched_rule = KNOWN_RULES.get(alertname, {})

    result: Dict[str, Any] = {
        "alertname": alertname,
        "matched": bool(matched_rule),
        "hypotheses": matched_rule.get("possible_causes", []),
        "queries": matched_rule.get("queries", []),
        "suggested_actions": matched_rule.get("actions", []),
    }

    need_llm = False
    if not matched_rule or len(result["hypotheses"]) > 1:
        need_llm = True

    result["need_llm"] = need_llm
    return result
