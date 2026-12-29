"""Shared evidence-constrained prompt, schema validation, and grounding logic."""

from typing import TypeVar

from pydantic import BaseModel

from app.agents.context import ProjectEvidence, build_agent_prompt
from app.agents.gemini import GeminiStructuredGenerator
from app.agents.grounding import validate_grounding

OutputModel = TypeVar("OutputModel", bound=BaseModel)


class EvidenceGroundedAgent:
    def __init__(self, generator: GeminiStructuredGenerator) -> None:
        self._generator = generator

    def _generate(
        self,
        *,
        task: str,
        user_request: str,
        evidence: ProjectEvidence,
        response_model: type[OutputModel],
    ) -> OutputModel:
        prompt = build_agent_prompt(
            task=task,
            user_request=user_request,
            evidence=evidence,
            output_schema=response_model.model_json_schema(),
        )
        result = self._generator.generate(prompt, response_model)
        validate_grounding(result, evidence)
        return result
