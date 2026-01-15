from __future__ import annotations

import json
import os
from pathlib import Path
from typing import List

from app.models.incident import Incident
from app.store.store_base import IncidentStore


class FileIncidentStore(IncidentStore):
    """File-based incident store for quick persistence."""

    def __init__(self, base_dir: str) -> None:
        self.base_path = Path(base_dir)
        self.base_path.mkdir(parents=True, exist_ok=True)

    async def save(self, incident: Incident) -> Incident:
        path = self.base_path / f"{incident.id}.json"
        data = json.loads(incident.model_dump_json())
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return incident

    async def list(self) -> List[Incident]:
        incidents: List[Incident] = []
        for file in sorted(self.base_path.glob("*.json")):
            obj = json.loads(file.read_text(encoding="utf-8"))
            incidents.append(Incident.model_validate(obj))
        return incidents

    async def get(self, incident_id: str) -> Incident | None:
        path = self.base_path / f"{incident_id}.json"
        if not path.exists():
            return None
        obj = json.loads(path.read_text(encoding="utf-8"))
        return Incident.model_validate(obj)
