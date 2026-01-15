from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class IncidentReport(BaseModel):
    summary: str
    details: Dict[str, Any] = Field(default_factory=dict)
    recommendations: List[str] = Field(default_factory=list)
    remediation: List[str] = Field(default_factory=list)


class Incident(BaseModel):
    """Normalized incident payload stored in history."""

    id: str
    created_at: datetime
    alert_raw: Dict[str, Any]
    incident: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    metrics_summary: Dict[str, Any] = Field(default_factory=dict)
    logs_excerpt: List[Dict[str, Any]] = Field(default_factory=list)
    rule_analysis_result: Dict[str, Any] = Field(default_factory=dict)
    final_report: IncidentReport
    final_report_text: str
    flags: Dict[str, Any] = Field(default_factory=dict)
