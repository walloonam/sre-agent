import pytest

from app.graph.workflow import WorkflowDeps, build_workflow


class DummyProm:
    async def query(self, query: str, time=None):
        return {"data": {"result": []}, "query": query}

    async def query_range(self, query: str, start: str, end: str, step: str = "60s"):
        return {"data": {"result": []}, "query": query, "start": start, "end": end, "step": step}


class DummyLoki:
    async def query_range(self, query: str, start: str, end: str, limit: int = 200, direction: str = "BACKWARD"):
        return {"data": {"result": []}, "query": query, "start": start, "end": end}


class DummyGemini:
    def available(self) -> bool:
        return False

    async def summarize(self, facts):
        return {"summary": "dummy"}


class DummyStore:
    async def save(self, incident):
        self.saved = incident
        return incident

    async def list(self):
        return []

    async def get(self, incident_id: str):
        return None


class DummySlack:
    def enabled(self) -> bool:
        return False

    async def send(self, payload):
        return None


class DummyRemediator:
    async def remediate(self, actions):
        return actions


@pytest.mark.asyncio
async def test_workflow_runs_minimally():
    deps: WorkflowDeps = {
        "prom": DummyProm(),
        "loki": DummyLoki(),
        "gemini": DummyGemini(),
        "store": DummyStore(),
        "slack": DummySlack(),
        "remediator": DummyRemediator(),
        "enable_gemini": False,
        "dry_run": True,
        "enable_remediation": False,
    }
    workflow = build_workflow(deps)
    state = {"alert_raw": {"status": "firing", "receiver": "sre", "alerts": []}}
    result = await workflow.ainvoke(state)
    assert "final_report_text" in result or "final_report" in result
