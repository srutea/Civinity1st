from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class AnalysisRequest:
    """Normalized payload passed to any replaceable AI verification provider."""

    title: str
    description: str
    location_label: str = ""
    source_url: str = ""
    language: str = "bn"


@dataclass(frozen=True)
class AnalysisResult:
    """Structured credibility output returned by an AI verification provider."""

    provider_name: str
    model_name: str
    verdict: str  # likely_true | misleading | false | unverifiable
    confidence: float
    summary: str
    extracted_claims: list[str] = field(default_factory=list)
    red_flags: list[str] = field(default_factory=list)


class AIProvider(Protocol):
    """Contract that every CitizenConnect AI verification adapter must satisfy."""

    name: str

    def is_configured(self) -> bool:
        ...

    def analyze_report(self, payload: AnalysisRequest) -> AnalysisResult:
        ...
