import os
import re
from typing import List, Optional
from app.schemas.agent_schema import (
    RootCauseAnalysisResult,
    HistoricalEvidenceItem,
    LogAnalysisResult
)

def _heuristic_root_cause_fallback(
    bug_text: str,
    log_analysis: Optional[LogAnalysisResult] = None,
    similar_bugs: Optional[List[dict]] = None
) -> RootCauseAnalysisResult:
    """
    Deterministic rule-based fallback for Root Cause Agent when no LLM key is configured
    or when LLM invocation fails.
    Correlates exception signatures, failure points, and retrieved historical defects.
    """
    text_lower = bug_text.lower()
    exc_type = log_analysis.exception_type if log_analysis else "Unknown Exception"
    failure_pt = log_analysis.failure_point if log_analysis else "Unknown location"
    
    evidence_items: List[HistoricalEvidenceItem] = []
    
    # Extract evidence from top similar bugs if available
    if similar_bugs:
        for idx, item in enumerate(similar_bugs[:3]):
            b_id = str(item.get("bug_id", f"HIST-{idx+101}"))
            b_title = str(item.get("title", "Historical Bug Report"))
            relevance_msg = f"Matches error pattern with similarity score {item.get('similarity_score', 0.8):.2f}"
            evidence_items.append(
                HistoricalEvidenceItem(
                    bug_id=b_id,
                    title=b_title,
                    relevance=relevance_msg
                )
            )

    # Heuristic root cause matching based on exception type and stack trace context
    if "nullpointer" in exc_type.lower() or "nullpointerexception" in text_lower:
        hypothesis = (
            f"Unchecked null reference dereference in {failure_pt}. "
            "A variable or object reference was accessed prior to null-validation or initialization check."
        )
        confidence = 0.90
    elif "connectionrefused" in exc_type.lower() or "sql" in exc_type.lower() or "database" in text_lower:
        hypothesis = (
            f"Database / network endpoint connection failure near {failure_pt}. "
            "Resource endpoint was unreachable, credentials expired, or connection pool was exhausted."
        )
        confidence = 0.88
    elif "keyerror" in exc_type.lower() or "indexerror" in exc_type.lower() or "typeerror" in exc_type.lower():
        hypothesis = (
            f"Data structure access violation in {failure_pt}. "
            "Attempted to read a non-existent dictionary key or out-of-bounds index from incoming payload."
        )
        confidence = 0.85
    elif "outofmemory" in exc_type.lower() or "memory" in text_lower:
        hypothesis = (
            f"Resource exhaustion fault at {failure_pt}. "
            "Memory usage exceeded allocated heap bounds, likely due to an unclosed stream or large dataset iteration."
        )
        confidence = 0.92
    else:
        hypothesis = (
            f"Runtime execution failure near {failure_pt}. "
            "Unhandled exception condition caused pipeline breakdown during processing."
        )
        confidence = 0.75

    if not evidence_items:
        evidence_items.append(
            HistoricalEvidenceItem(
                bug_id="HIST-GENERIC",
                title="Generic Exception Standard Resolution Knowledgebase",
                relevance="Corresponds to common runtime exception patterns in the knowledgebase."
            )
        )

    return RootCauseAnalysisResult(
        cause_hypothesis=hypothesis,
        confidence_score=confidence,
        supporting_evidence=evidence_items,
        used_fallback=True
    )

def run_root_cause_agent(
    raw_text: str,
    cleaned_text: Optional[str] = None,
    log_analysis: Optional[LogAnalysisResult] = None,
    similar_bugs: Optional[List[dict]] = None
) -> RootCauseAnalysisResult:
    """
    Root Cause Agent:
    Uses RAG retrieval over historical defect knowledge base (FAISS index) and log analysis findings
    to reason about the probable root cause of the submitted bug.
    
    Returns:
    - RootCauseAnalysisResult (cause_hypothesis, confidence_score, supporting_evidence, used_fallback)
    """
    text_to_analyze = cleaned_text or raw_text

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _heuristic_root_cause_fallback(text_to_analyze, log_analysis, similar_bugs)

    try:
        from langchain_core.prompts import PromptTemplate
        from langchain_core.output_parsers import JsonOutputParser

        if os.getenv("GEMINI_API_KEY"):
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=os.getenv("GEMINI_API_KEY"))
        else:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(model="gpt-3.5-turbo", openai_api_key=os.getenv("OPENAI_API_KEY"))

        parser = JsonOutputParser(pydantic_object=RootCauseAnalysisResult)

        prompt = PromptTemplate(
            template=(
                "You are an expert Root Cause Analysis AI Agent.\n"
                "Analyze the following bug report, log diagnostics, and retrieved historical defect evidence.\n"
                "Formulate a precise root cause hypothesis, assign a confidence score (0.0 to 1.0), and select supporting historical evidence.\n\n"
                "Bug Report Content:\n{bug_text}\n\n"
                "Log Analysis Diagnostics:\n{log_diagnostics}\n\n"
                "Retrieved Historical Bugs (FAISS RAG):\n{similar_context}\n\n"
                "{format_instructions}\n"
            ),
            input_variables=["bug_text", "log_diagnostics", "similar_context"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )

        log_diag_str = log_analysis.model_dump_json() if log_analysis else "None provided"
        similar_str = str(similar_bugs) if similar_bugs else "No historical matches retrieved"

        chain = prompt | llm | parser
        res_dict = chain.invoke({
            "bug_text": text_to_analyze,
            "log_diagnostics": log_diag_str,
            "similar_context": similar_str
        })

        valid_keys = RootCauseAnalysisResult.model_fields.keys()
        res_dict = {k: v for k, v in res_dict.items() if k in valid_keys}
        res_dict["used_fallback"] = False
        return RootCauseAnalysisResult(**res_dict)

    except Exception as e:
        result = _heuristic_root_cause_fallback(text_to_analyze, log_analysis, similar_bugs)
        result.cause_hypothesis = f"[LLM Fallback] {result.cause_hypothesis}"
        result.used_fallback = True
        return result
