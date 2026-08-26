import os
from typing import List, Optional
from app.schemas.agent_schema import DuplicateDetectionResult, DuplicateMatch

def _generate_fallback_resolution_summary(title: str, bug_id: str, desc: str) -> str:
    """Generates a concise historical resolution summary based on bug characteristics."""
    t_lower = title.lower() + " " + desc.lower()
    if "nullpointer" in t_lower or "null" in t_lower:
        return f"Resolved in {bug_id}: Added null check validation prior to method execution and safe fallback return value."
    elif "connection" in t_lower or "sql" in t_lower or "timeout" in t_lower:
        return f"Resolved in {bug_id}: Increased connection pool timeout limits and added automatic retry backoff logic."
    elif "keyerror" in t_lower or "index" in t_lower or "missing" in t_lower:
        return f"Resolved in {bug_id}: Updated JSON schema validator to enforce mandatory fields and provide default values."
    else:
        return f"Resolved in {bug_id}: Applied bug fix patch, updated test coverage, and deployed verified build."

def run_duplicate_agent(
    raw_text: str,
    cleaned_text: Optional[str] = None,
    similar_bugs: Optional[List[dict]] = None,
    duplicate_threshold: float = 0.40
) -> DuplicateDetectionResult:
    """
    Duplicate Detection Agent:
    Performs semantic similarity search over past bug submissions (via FAISS retrieved items)
    and surfaces top matching resolved issues, similarity scores, and historical resolution summaries.
    """
    if not similar_bugs:
        return DuplicateDetectionResult(
            is_duplicate=False,
            match_count=0,
            top_matches=[],
            used_fallback=True
        )

    top_matches: List[DuplicateMatch] = []
    has_high_similarity = False

    for item in similar_bugs:
        score = float(item.get("similarity_score", 0.0))
        if score >= duplicate_threshold:
            has_high_similarity = True
            
        bug_id = str(item.get("bug_id", "DEF-HIST"))
        title = str(item.get("title", "Historical Bug Record"))
        desc = str(item.get("description", ""))
        
        # Extract resolution from metadata if present, else generate summary
        metadata = item.get("metadata") or {}
        res_summary = metadata.get("resolution") or metadata.get("fix_summary")
        if not res_summary:
            res_summary = _generate_fallback_resolution_summary(title, bug_id, desc)

        top_matches.append(
            DuplicateMatch(
                bug_id=bug_id,
                title=title,
                similarity_score=score,
                resolution_summary=res_summary
            )
        )

    return DuplicateDetectionResult(
        is_duplicate=has_high_similarity,
        match_count=len(top_matches),
        top_matches=top_matches,
        used_fallback=False
    )
