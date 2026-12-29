"""Generate evidence-grounded user stories and documentation packages."""

from app.agents.base import EvidenceGroundedAgent
from app.agents.context import ProjectEvidence
from app.agents.schemas import (
    DocumentationDraft,
    ScopeExtraction,
)


class DocumentationGenerationAgent(EvidenceGroundedAgent):
    def generate(
        self,
        scope: ScopeExtraction,
        evidence: ProjectEvidence,
    ) -> DocumentationDraft:
        return self._generate(
            task=(
                "Generate concise user stories from documented project goals and "
                "deliverables. Each story must have a role, benefit, acceptance "
                "criteria, and exact supporting evidence. Do not invent features "
                "or acceptance criteria. If the retrieved evidence does not establish "
                "a requirement, omit the story and report the missing information."
            ),
            user_request=(
                "Generate grounded user stories from this extracted scope:\n"
                + scope.model_dump_json()
            ),
            evidence=evidence,
            response_model=DocumentationDraft,
        )
