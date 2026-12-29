"""Evidence-grounded conversational project question answering."""

from app.agents.base import EvidenceGroundedAgent
from app.agents.context import ProjectEvidence
from app.agents.schemas import AssistantAnswer


class ProjectAssistantAgent(EvidenceGroundedAgent):
    def answer(
        self,
        question: str,
        evidence: ProjectEvidence,
    ) -> AssistantAnswer:
        return self._generate(
            task=(
                "Answer the project question using only supplied evidence. "
                "Every factual statement must be supported by a verbatim quote "
                "and source_id. If the evidence is insufficient, set confidence "
                "to insufficient_evidence and say what could not be established. "
                "For status questions such as 'Are we on track?', describe facts "
                "and conditional implications; never claim the future is certain."
            ),
            user_request=question,
            evidence=evidence,
            response_model=AssistantAnswer,
        )
