"""Identify evidence-backed project risks and compute deterministic severity."""

from app.agents.base import EvidenceGroundedAgent
from app.agents.context import ProjectEvidence
from app.agents.schemas import (
    ImpactBand,
    ProbabilityBand,
    RiskAnalysis,
    RiskAnalysisDraft,
    RiskFinding,
    RiskSeverity,
)

_BAND_SCORE = {"low": 1, "medium": 2, "high": 3}

_SCORING_METHOD = (
    "Risk score = probability band (low=1, medium=2, high=3) multiplied by "
    "impact band (low=1, medium=2, high=3). Scores 1-2 are low, 3-5 medium, "
    "and 6-9 high. If either band is unknown, the score and severity are unknown."
)


def score_risk(probability: ProbabilityBand, impact: ImpactBand) -> tuple[int | None, RiskSeverity]:
    probability_score = _BAND_SCORE.get(probability.value)
    impact_score = _BAND_SCORE.get(impact.value)
    if probability_score is None or impact_score is None:
        return None, RiskSeverity.UNKNOWN

    score = probability_score * impact_score
    if score <= 2:
        severity = RiskSeverity.LOW
    elif score <= 5:
        severity = RiskSeverity.MEDIUM
    else:
        severity = RiskSeverity.HIGH
    return score, severity


class RiskDetectionForecastingAgent(EvidenceGroundedAgent):
    def analyze(
        self,
        evidence: ProjectEvidence,
    ) -> RiskAnalysis:
        draft = self._generate(
            task=(
                "Find documented risks, schedule delays, dependency gaps, delivery "
                "challenges, and incomplete work. Label each as documented_fact, "
                "ai_inferred, or forecast. Use unknown probability or impact when "
                "the sources do not support a band. Recommend mitigations only as "
                "proposals; never invent an assigned owner or claim a future event "
                "is certain. Delivery implications must be conditional."
            ),
            user_request="Identify evidence-backed project delivery risks and forecasts.",
            evidence=evidence,
            response_model=RiskAnalysisDraft,
        )
        findings: list[RiskFinding] = []
        for risk in draft.risks:
            score, severity = score_risk(risk.probability, risk.impact)
            findings.append(
                RiskFinding(
                    **risk.model_dump(),
                    risk_id=f"R-{len(findings) + 1:03d}",
                    risk_score=score,
                    severity=severity,
                    future_event_is_certain=False,
                )
            )
        return RiskAnalysis(
            risks=findings,
            missing_information=list(draft.missing_information),
            scoring_method=_SCORING_METHOD,
            forecast_notice=(
                "Probability and impact bands are evidence-informed estimates, not "
                "calibrated probabilities. A forecast describes a possibility, not "
                "a certain future event."
            ),
        )
