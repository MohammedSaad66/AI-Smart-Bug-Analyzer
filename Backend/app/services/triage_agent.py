import os
import re
from typing import List, Optional
from app.schemas.agent_schema import TriageAnalysisResult

def _heuristic_triage_fallback(bug_text: str, similar_bugs: Optional[List[dict]] = None) -> TriageAnalysisResult:
    """
    Deterministic rule-based fallback for Triage Agent when no LLM key is configured or API calls fail.
    Analyzes keywords, exception severe patterns, and context.
    """
    text_lower = bug_text.lower()
    
    # 1. Severity & Priority determination
    if any(k in text_lower for k in ["outofmemory", "fatal", "system crash", "kernel panic", "data loss", "deadlock", "security breach"]):
        severity = "Critical"
        priority = "P0"
        confidence = 0.95
        reason = "Detected critical system-level fault, memory exhaustion, or fatal crash pattern."
    elif any(k in text_lower for k in ["nullpointerexception", "nullpointer", "connectionrefused", "sql-exception", "sqlexception", "accessdenied", "permissiondenied", "500 internal"]):
        severity = "High"
        priority = "P1"
        confidence = 0.88
        reason = "Detected unhandled exception or service blocking failure affecting runtime operations."
    elif any(k in text_lower for k in ["timeout", "slow", "deprecated", "bad request", "404", "typeerror", "valueerror", "indexerror"]):
        severity = "Medium"
        priority = "P2"
        confidence = 0.82
        reason = "Detected functional error, unexpected parameter type, or localized request failure."
    else:
        severity = "Low"
        priority = "P3"
        confidence = 0.75
        reason = "Minor anomaly or generic issue report without critical error signatures."

    # 2. Affected Component determination
    if any(k in text_lower for k in ["auth", "token", "login", "password", "security", "permission", "jwt", "oauth"]):
        component = "Authentication & Security"
    elif any(k in text_lower for k in ["sql", "database", "query", "postgres", "mysql", "mongo", "db", "orm", "repository"]):
        component = "Database & Persistence"
    elif any(k in text_lower for k in ["http", "api", "endpoint", "controller", "filter", "servlet", "route", "rest"]):
        component = "API & Network Controller"
    elif any(k in text_lower for k in ["gui", "ui", "render", "button", "css", "html", "react", "view", "frontend"]):
        component = "UI & Frontend"
    elif any(k in text_lower for k in ["memory", "heap", "thread", "ioexception", "file", "disk", "server", "docker"]):
        component = "System & Infrastructure"
    else:
        component = "Core Application Logic"

    return TriageAnalysisResult(
        severity=severity,
        priority=priority,
        affected_component=component,
        confidence_score=confidence,
        reasoning=reason,
        used_fallback=True
    )

def run_triage_agent(
    raw_text: str,
    cleaned_text: Optional[str] = None,
    similar_bugs: Optional[List[dict]] = None
) -> TriageAnalysisResult:
    """
    Triage Agent: Predicts Severity, Priority, Affected Component, Confidence Score, and Reasoning.
    
    Path 1 (LangChain LLM): Activated if GEMINI_API_KEY or OPENAI_API_KEY is defined in environment.
    Path 2 (Rule-Based Fallback): Activated if API key is missing or network call fails.
    """
    text_to_analyze = cleaned_text or raw_text

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _heuristic_triage_fallback(text_to_analyze, similar_bugs)

    try:
        # LangChain structured analysis path
        from langchain_core.prompts import PromptTemplate
        from langchain_core.output_parsers import JsonOutputParser
        
        # If Gemini key is set, try using ChatGoogleGenerativeAI
        if os.getenv("GEMINI_API_KEY"):
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=os.getenv("GEMINI_API_KEY"))
        else:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(model="gpt-3.5-turbo", openai_api_key=os.getenv("OPENAI_API_KEY"))

        parser = JsonOutputParser(pydantic_object=TriageAnalysisResult)
        
        prompt = PromptTemplate(
            template=(
                "You are an expert Defect Triage AI Agent.\n"
                "Analyze the following bug report / stack trace and triage it.\n\n"
                "Bug Report Content:\n{bug_text}\n\n"
                "Historical Context:\n{similar_context}\n\n"
                "{format_instructions}\n"
            ),
            input_variables=["bug_text", "similar_context"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )

        similar_str = str(similar_bugs) if similar_bugs else "None available"
        chain = prompt | llm | parser
        res_dict = chain.invoke({"bug_text": text_to_analyze, "similar_context": similar_str})
        
        # Remove any extra keys the LLM may have added that pydantic doesn't expect
        valid_keys = TriageAnalysisResult.model_fields.keys()
        res_dict = {k: v for k, v in res_dict.items() if k in valid_keys}
        res_dict["used_fallback"] = False
        return TriageAnalysisResult(**res_dict)

    except Exception as e:
        # Fall back cleanly if LLM call or parsing fails
        result = _heuristic_triage_fallback(text_to_analyze, similar_bugs)
        result.reasoning = f"[LLM Error - Rule Fallback] {result.reasoning}"
        result.used_fallback = True
        return result
