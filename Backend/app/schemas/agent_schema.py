from pydantic import BaseModel, Field
from typing import List, Optional

class TriageAnalysisResult(BaseModel):
    severity: str = Field(description="Severity level: Critical | High | Medium | Low")
    priority: str = Field(description="Priority level: P0 | P1 | P2 | P3")
    affected_component: str = Field(description="Main affected component (e.g. Authentication, Database, UI, Security, API)")
    confidence_score: float = Field(ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    reasoning: str = Field(description="Short 1-2 sentence explanation for the triage decision")
    used_fallback: bool = Field(default=False, description="True if rule-based fallback was used instead of LLM")

class LogAnalysisResult(BaseModel):
    exception_type: str = Field(description="Identified exception or error type (e.g. NullPointerException, ConnectionRefusedError)")
    failure_point: str = Field(description="File, class, function, or line number where failure occurred")
    affected_code_path: List[str] = Field(default_factory=list, description="Ordered list of execution frames or trace steps")
    error_summary: str = Field(description="Extracted key error message or description")
    used_fallback: bool = Field(default=True, description="True if regex fallback was used instead of LLM")

class HistoricalEvidenceItem(BaseModel):
    bug_id: str = Field(description="Historical defect ID or tag")
    title: str = Field(description="Historical defect title or summary")
    relevance: str = Field(description="Explanation of how this historical bug supports the root cause hypothesis")

class RootCauseAnalysisResult(BaseModel):
    cause_hypothesis: str = Field(description="Probable root cause explanation for the reported bug")
    confidence_score: float = Field(ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    supporting_evidence: List[HistoricalEvidenceItem] = Field(default_factory=list, description="Historical defect evidence items supporting hypothesis")
    used_fallback: bool = Field(default=False, description="True if rule-based fallback was used instead of LLM")

class DuplicateMatch(BaseModel):
    bug_id: str = Field(description="Duplicate defect ID")
    title: str = Field(description="Duplicate defect title")
    similarity_score: float = Field(ge=0.0, le=1.0, description="Semantic similarity score")
    resolution_summary: str = Field(description="Summary of historical resolution or fix applied")

class DuplicateDetectionResult(BaseModel):
    is_duplicate: bool = Field(description="True if similarity score exceeds duplicate threshold (>= 0.75)")
    match_count: int = Field(default=0, description="Count of duplicate or highly similar matches found")
    top_matches: List[DuplicateMatch] = Field(default_factory=list, description="Top matching duplicate bug records")
    used_fallback: bool = Field(default=False, description="True if heuristic calculation was used")

class RemediationResult(BaseModel):
    actionable_fix: str = Field(description="Step-by-step fix recommendation grounded in evidence & root cause")
    code_example: Optional[str] = Field(default=None, description="Illustrative code fix or configuration snippet")
    prevention_tips: List[str] = Field(default_factory=list, description="Best practices to prevent bug recurrence")
    used_fallback: bool = Field(default=False, description="True if rule-based fallback was used")

class CombinedBugAnalysis(BaseModel):
    triage: TriageAnalysisResult
    log_analysis: LogAnalysisResult
    root_cause: Optional[RootCauseAnalysisResult] = None
    duplicate_detection: Optional[DuplicateDetectionResult] = None
    remediation: Optional[RemediationResult] = None
    analyzed_at: str = Field(description="ISO 8601 timestamp of analysis execution")
    agent_status: str = Field(default="completed", description="Execution status: completed | partial_llm | fallback_rules")
