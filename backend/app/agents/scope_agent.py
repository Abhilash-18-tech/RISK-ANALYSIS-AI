"""Extract project scope, dates, responsibilities, gaps, and conflicts."""

from app.agents.base import EvidenceGroundedAgent
from app.agents.context import ProjectEvidence
from app.agents.schemas import ScopeExtraction


class ScopeDeliverableExtractionAgent(EvidenceGroundedAgent):
    def analyze(
        self,
        evidence: ProjectEvidence,
    ) -> ScopeExtraction:
        result = self._generate(
            task=(
                "Extract project name, goals, objectives, deliverables, milestones, "
                "timelines, deadlines, team responsibilities, missing information, "
                "and conflicts. Preserve source wording for dates and ownership. "
                "Use null when a field is not explicitly established."
            ),
            user_request="Extract the documented project scope and deliverables.",
            evidence=evidence,
            response_model=ScopeExtraction,
        )
        return result
