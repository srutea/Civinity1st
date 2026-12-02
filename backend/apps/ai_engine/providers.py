import os

from .base import AnalysisRequest, AnalysisResult


class MockAIProvider:
    """Deterministic local provider used when no external AI key is configured."""

    name = "mock"
    model_name = "mock-rule-v1"

    def is_configured(self) -> bool:
        return True

    def analyze_report(self, payload: AnalysisRequest) -> AnalysisResult:
        return AnalysisResult(
            provider_name=self.name,
            model_name=self.model_name,
            verdict="unverifiable",
            confidence=0.5,
            summary="Phase 0 mock analysis active. Connect Gemini or OpenAI for live verification.",
            extracted_claims=[payload.title] if payload.title else [],
            red_flags=[],
        )


class GeminiAIProvider:
    """Google Gemini adapter for replaceable CitizenConnect credibility analysis."""

    name = "gemini"

    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def analyze_report(self, payload: AnalysisRequest) -> AnalysisResult:
        if not self.is_configured():
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        # Live prompt pipeline will be implemented in Phase 3.
        return AnalysisResult(
            provider_name=self.name,
            model_name=self.model_name,
            verdict="unverifiable",
            confidence=0.0,
            summary="Gemini adapter configured; Phase 3 pipeline pending.",
        )
