"""Transparent, deterministic project health scoring."""

from app.agents.schemas import (
    HealthDimension,
    HealthStatus,
    ProjectHealthReport,
    ProjectIntelligenceReport,
    RiskSeverity,
)


class ProjectHealthService:
    _METHODOLOGY = (
        "Overall score = 40 percent scope clarity + 35 percent timeline risk "
        "health + 25 percent blocker health. Scope clarity starts at 100 and "
        "loses points for missing scope fields, gaps, and conflicts. Timeline "
        "health starts at 100 and loses points for schedule/delivery risks "
        "according to their deterministic severity. Blocker health starts at "
        "100 and loses points for blockers, unresolved decisions, unresolved "
        "issues, and incomplete actions. Scores 80-100 are healthy, 60-79 "
        "are at-risk, 0-59 are critical, and unknown means required analysis "
        "was unavailable."
    )

    def calculate(
        self,
        report: ProjectIntelligenceReport,
    ) -> ProjectHealthReport:
        scope_dimension = self._scope_health(report)
        timeline_dimension = self._timeline_health(report)
        blocker_dimension = self._blocker_health(report)

        weighted_total = 0.0
        available_weight = 0.0
        for dimension, weight in (
            (scope_dimension, 0.40),
            (timeline_dimension, 0.35),
            (blocker_dimension, 0.25),
        ):
            if dimension.status != HealthStatus.UNKNOWN:
                weighted_total += dimension.score * weight
                available_weight += weight

        if available_weight == 0:
            overall_score = 0
            overall_status = HealthStatus.UNKNOWN
        else:
            overall_score = round(weighted_total / available_weight)
            overall_status = self._status_from_score(overall_score)

        return ProjectHealthReport(
            overall_score=overall_score,
            overall_status=overall_status,
            scope_clarity=scope_dimension,
            timeline_risk=timeline_dimension,
            blocker_health=blocker_dimension,
            methodology=self._METHODOLOGY,
            source_documents=list(report.source_documents),
        )

    @staticmethod
    def _status_from_score(score: int) -> HealthStatus:
        if score >= 80:
            return HealthStatus.HEALTHY
        if score >= 60:
            return HealthStatus.AT_RISK
        return HealthStatus.CRITICAL

    def _scope_health(
        self,
        report: ProjectIntelligenceReport,
    ) -> HealthDimension:
        if report.scope is None:
            return HealthDimension(
                name="Scope clarity",
                score=0,
                status=HealthStatus.UNKNOWN,
                summary="Scope analysis was unavailable.",
                contributing_factors=["Scope agent did not return a successful analysis."],
            )

        scope = report.scope
        score = 100
        factors: list[str] = []
        missing_fields = sum(
            10
            for value in (
                scope.project_name,
                scope.goals,
                scope.objectives,
                scope.deliverables,
                scope.milestones,
                scope.deadlines,
            )
            if not value
        )
        if missing_fields:
            score -= missing_fields
            factors.append(f"{missing_fields // 10} core scope field(s) were not established.")
        if scope.missing_information:
            gap_penalty = min(40, 8 * len(scope.missing_information))
            score -= gap_penalty
            factors.append(f"{len(scope.missing_information)} missing-information item(s).")
        if scope.conflicts:
            conflict_penalty = min(36, 12 * len(scope.conflicts))
            score -= conflict_penalty
            factors.append(f"{len(scope.conflicts)} scope conflict(s).")
        score = max(0, score)
        if not factors:
            factors.append("No core scope gaps or conflicts were found in retrieved evidence.")
        return HealthDimension(
            name="Scope clarity",
            score=score,
            status=self._status_from_score(score),
            summary="Scope health reflects established fields, gaps, and conflicts.",
            contributing_factors=factors,
        )

    def _timeline_health(
        self,
        report: ProjectIntelligenceReport,
    ) -> HealthDimension:
        if report.risks is None:
            return HealthDimension(
                name="Timeline risk",
                score=0,
                status=HealthStatus.UNKNOWN,
                summary="Timeline risk analysis was unavailable.",
                contributing_factors=["Risk agent did not return a successful analysis."],
            )

        score = 100
        factors: list[str] = []
        penalties = {
            RiskSeverity.HIGH: 25,
            RiskSeverity.MEDIUM: 15,
            RiskSeverity.LOW: 8,
            RiskSeverity.UNKNOWN: 5,
        }
        relevant = [
            risk
            for risk in report.risks.risks
            if risk.category.value in {"schedule", "delivery"}
        ]
        for risk in relevant:
            score -= penalties[risk.severity]
            factors.append(
                f"{risk.category.value} risk '{risk.risk_id}' has "
                f"{risk.severity.value} severity."
            )
        score = max(0, score)
        if not factors:
            factors.append("No schedule or delivery risks were identified in retrieved evidence.")
        return HealthDimension(
            name="Timeline risk",
            score=score,
            status=self._status_from_score(score),
            summary="Timeline health reflects schedule and delivery risk severity.",
            contributing_factors=factors,
        )

    def _blocker_health(
        self,
        report: ProjectIntelligenceReport,
    ) -> HealthDimension:
        if report.blockers_and_actions is None:
            return HealthDimension(
                name="Blocker health",
                score=0,
                status=HealthStatus.UNKNOWN,
                summary="Blocker and action analysis was unavailable.",
                contributing_factors=["Blocker/action agent did not return a successful analysis."],
            )

        analysis = report.blockers_and_actions
        score = 100
        factors: list[str] = []
        blockers = sum(item.kind.value == "blocker" for item in analysis.blockers)
        unresolved_issues = sum(
            item.kind.value == "unresolved_issue" for item in analysis.blockers
        )
        pending_decisions = sum(
            item.kind.value == "pending_decision" for item in analysis.blockers
        )
        incomplete_actions = sum(
            item.status.value in {"open", "pending", "in_progress", "blocked"}
            for item in analysis.action_items
        )
        if blockers:
            score -= 20 * blockers
            factors.append(f"{blockers} blocker(s).")
        if unresolved_issues:
            score -= 10 * unresolved_issues
            factors.append(f"{unresolved_issues} unresolved issue(s).")
        if pending_decisions:
            score -= 10 * pending_decisions
            factors.append(f"{pending_decisions} pending decision(s).")
        if incomplete_actions:
            score -= 5 * incomplete_actions
            factors.append(f"{incomplete_actions} incomplete action item(s).")
        score = max(0, score)
        if not factors:
            factors.append("No blockers or incomplete actions were found in retrieved evidence.")
        return HealthDimension(
            name="Blocker health",
            score=score,
            status=self._status_from_score(score),
            summary="Blocker health reflects blockers, unresolved decisions, and incomplete actions.",
            contributing_factors=factors,
        )
