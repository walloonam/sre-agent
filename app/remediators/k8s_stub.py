import logging
from typing import List

logger = logging.getLogger(__name__)


ALLOWLIST_ACTIONS = {"rollout_restart", "scale"}


class K8sRemediator:
    """Dry-run friendly remediation stub."""

    def __init__(self, dry_run: bool = True, enable_remediation: bool = False) -> None:
        self.dry_run = dry_run
        self.enable_remediation = enable_remediation

    def allowed(self, action: str) -> bool:
        return action in ALLOWLIST_ACTIONS

    async def remediate(self, actions: List[str]) -> List[str]:
        executed: List[str] = []
        for action in actions:
            if not self.allowed(action):
                logger.info("Skip non-allowlisted action: %s", action)
                continue
            if self.dry_run or not self.enable_remediation:
                logger.info("DRY-RUN remediation: %s", action)
                executed.append(f"DRY-RUN: {action}")
            else:
                # Placeholder for real kubernetes API call
                logger.info("Executing remediation: %s", action)
                executed.append(f"EXECUTED: {action}")
        return executed
