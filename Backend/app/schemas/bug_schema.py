from pydantic import BaseModel, Field
from typing import List, Optional

class BugTextSubmissionRequest(BaseModel):
    title: Optional[str] = Field(default="Untitled Bug Report", description="Short title or summary of the bug")
    text: str = Field(..., min_length=5, description="Full text of the bug report or stack trace")

class BugChunkInfo(BaseModel):
    chunk_index: int
    content: str
    char_length: int

class SimilarBugResult(BaseModel):
    bug_id: str
    title: str
    description: str
    similarity_score: float
    metadata: Optional[dict] = None

from app.schemas.agent_schema import CombinedBugAnalysis

class BugSubmissionResponse(BaseModel):
    submission_id: str
    original_length: int
    cleaned_text: str
    chunks: List[BugChunkInfo]
    similar_bugs: List[SimilarBugResult]
    analysis: Optional[CombinedBugAnalysis] = None
    message: str

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=3, description="Query text to search historical bugs")
    top_k: int = Field(default=3, ge=1, le=10, description="Number of similar bugs to retrieve")

class IndexDatasetRequest(BaseModel):
    limit: int = Field(default=500, ge=1, le=5000, description="Number of dataset records to index")
    force_reindex: bool = Field(default=False, description="Force rebuild of FAISS index")

class ResolveBugRequest(BaseModel):
    actual_fix: Optional[str] = Field(default=None, description="User provided actual fix / resolution details")


class ResolveBugResponse(BaseModel):
    submission_id: str
    status: str
    actual_fix: str
    kb_updated: bool
    message: str

class ComponentMetric(BaseModel):
    component: str
    count: int
    percentage: float

class ExceptionClusterMetric(BaseModel):
    exception_type: str
    count: int
    percentage: float

class SystemicPatternMetric(BaseModel):
    theme: str
    affected_area: str
    frequency_count: int
    description: str
    recommendation: str

class PatternAnalyticsResponse(BaseModel):
    total_submissions: int
    total_resolved: int
    total_open: int
    kb_growth_count: int
    resolution_rate_percent: float
    affected_components: List[ComponentMetric]
    severity_distribution: dict
    priority_distribution: dict
    exception_clusters: List[ExceptionClusterMetric]
    systemic_patterns: List[SystemicPatternMetric]
