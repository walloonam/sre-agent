from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List

from app.models.incident import Incident


class IncidentStore(ABC):
    """Abstract incident storage."""

    @abstractmethod
    async def save(self, incident: Incident) -> Incident:
        raise NotImplementedError

    @abstractmethod
    async def list(self) -> List[Incident]:
        raise NotImplementedError

    @abstractmethod
    async def get(self, incident_id: str) -> Incident | None:
        raise NotImplementedError
