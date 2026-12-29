"""Explicit errors for project-analysis retrieval, generation, and grounding."""


class ProjectAnalysisError(RuntimeError):
    """Base class for analysis failures safe to report to API callers."""


class NoProjectEvidenceError(ProjectAnalysisError):
    """Raised when the requested analysis has no retrieved source chunks."""


class GeminiConfigurationError(ProjectAnalysisError):
    """Raised when Gemini cannot be configured without the required API key."""


class GeminiGenerationError(ProjectAnalysisError):
    """Raised when Gemini fails to return a schema-valid analysis."""


class EvidenceValidationError(ProjectAnalysisError):
    """Raised when generated evidence does not match retrieved source text."""
