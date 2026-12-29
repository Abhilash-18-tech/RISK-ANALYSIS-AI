"""Extract current blockers, pending decisions, and grounded action items."""

from app.agents.base import EvidenceGroundedAgent
from app.agents.context import ProjectEvidence
from app.agents.schemas import BlockerAndActionAnalysis


class BlockerActionIdentificationAgent(EvidenceGroundedAgent):
    def analyze(
        self,
        evidence: ProjectEvidence,
    ) -> BlockerAndActionAnalysis:
        result = self._generate(
            task=(
                "Extract current blockers, unresolved issues, pending decisions, "
                "and action items. For every item cite exact supporting evidence. "
                "Copy an owner and deadline only when explicitly stated; otherwise "
                "return null. Only set status to 'blocked', 'open', 'pending', "
                "'in_progress', or 'completed' when the cited quote explicitly "
                "supports that status (e.g., 'blocked', 'open', 'pending', "
                "'not started', 'unresolved', 'awaiting', 'in progress', "
                "'completed'); otherwise use 'unknown'. Never assume a task is completed."
            ),
            user_request="Identify current blockers, pending decisions, and project actions.",
            evidence=evidence,
            response_model=BlockerAndActionAnalysis,
        )
        return result
