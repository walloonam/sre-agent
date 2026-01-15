from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request

from app.models.alertmanager import AlertmanagerWebhook
from app.store.store_base import IncidentStore
from app.graph.workflow import WorkflowState

router = APIRouter()


def get_store(request: Request) -> IncidentStore:
    store: IncidentStore = request.app.state.store
    return store


def get_workflow(request: Request):
    return request.app.state.workflow


@router.post("/webhook/alertmanager")
async def alertmanager_webhook(
    payload: AlertmanagerWebhook,
    workflow=Depends(get_workflow),
) -> Dict[str, Any]:
    initial: WorkflowState = {"alert_raw": payload.model_dump()}
    result = await workflow.ainvoke(initial)
    return {"status": "ok", "result": result}


@router.get("/incidents")
async def list_incidents(store: IncidentStore = Depends(get_store)):
    incidents = await store.list()
    return {"items": incidents}


@router.get("/incidents/{incident_id}")
async def get_incident(incident_id: str, store: IncidentStore = Depends(get_store)):
    incident = await store.get(incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.get("/healthz")
async def healthz():
    return {"status": "ok"}


@router.get("/readyz")
async def readyz(request: Request):
    ready = bool(request.app.state.workflow)
    return {"ready": ready}
