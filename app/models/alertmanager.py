from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AlertLabel(BaseModel):
    alertname: str
    severity: Optional[str] = None
    instance: Optional[str] = None
    job: Optional[str] = None
    namespace: Optional[str] = None
    pod: Optional[str] = None
    node: Optional[str] = None
    service: Optional[str] = None
    app: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)


class AlertAnnotation(BaseModel):
    summary: Optional[str] = None
    description: Optional[str] = None
    runbook_url: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)


class Alert(BaseModel):
    status: str
    labels: Dict[str, Any]
    annotations: Dict[str, Any] = Field(default_factory=dict)
    startsAt: Optional[str] = None
    endsAt: Optional[str] = None
    generatorURL: Optional[str] = None
    fingerprint: Optional[str] = None


class AlertmanagerWebhook(BaseModel):
    receiver: str
    status: str
    alerts: List[Alert]
    groupLabels: Dict[str, Any] = Field(default_factory=dict)
    commonLabels: Dict[str, Any] = Field(default_factory=dict)
    commonAnnotations: Dict[str, Any] = Field(default_factory=dict)
    externalURL: Optional[str] = None
    version: Optional[str] = None
    groupKey: Optional[str] = None
