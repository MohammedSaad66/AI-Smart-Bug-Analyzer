import os
from typing import List, Optional
from app.schemas.agent_schema import (
    RemediationResult,
    TriageAnalysisResult,
    LogAnalysisResult,
    RootCauseAnalysisResult,
    DuplicateDetectionResult
)

def _heuristic_remediation_fallback(
    bug_text: str,
    triage: Optional[TriageAnalysisResult] = None,
    log_analysis: Optional[LogAnalysisResult] = None,
    root_cause: Optional[RootCauseAnalysisResult] = None,
    duplicates: Optional[DuplicateDetectionResult] = None
) -> RemediationResult:
    """
    Deterministic rule-based fallback for Remediation Agent when no LLM key is set.
    Generates actionable, grounded fix steps referencing failure point, root cause, and evidence.
    """
    exc_type = log_analysis.exception_type if log_analysis else "Error"
    failure_pt = log_analysis.failure_point if log_analysis else "target method"
    cause_hyp = root_cause.cause_hypothesis if root_cause else "Runtime execution anomaly"
    
    # Grounding reference to duplicate resolution if found
    evidence_ref = ""
    if duplicates and duplicates.top_matches:
        top_m = duplicates.top_matches[0]
        evidence_ref = f" (Referencing past resolution from {top_m.bug_id}: '{top_m.resolution_summary}')"

    if "nullpointer" in exc_type.lower() or "nullpointerexception" in bug_text.lower():
        actionable_fix = (
            f"1. Open the file containing {failure_pt}.\n"
            f"2. Add explicit null guard condition before dereferencing variables (e.g. `if (tokenHeader == null || tokenHeader.isEmpty())`).\n"
            f"3. Return appropriate HTTP 401 Unauthorized or thrown custom AuthenticationException instead of crashing.\n"
            f"4. Add unit test coverage verifying request behavior when authorization headers are missing.{evidence_ref}"
        )
        code_example = (
            "// Proposed Refactoring Fix for " + failure_pt + "\n"
            "if (tokenHeader == null || tokenHeader.trim().isEmpty()) {\n"
            "    logger.warn(\"Missing or empty authorization header in request\");\n"
            "    throw new InvalidTokenException(\"Authorization token is required\");\n"
            "}\n"
            "return tokenHeader.equals(expectedToken);"
        )
        prevention_tips = [
            "Use `@NonNull` / `@Nullable` annotations or Java `Optional<T>` wrappers.",
            "Enforce strict API request payload validation middleware.",
            "Include automated integration test cases for missing/null header fields."
        ]
    elif "keyerror" in exc_type.lower():
        actionable_fix = (
            f"1. Inspect payload handling around {failure_pt}.\n"
            f"2. Replace direct dictionary access `request.json['user_id']` with safe getter `request.json.get('user_id')`.\n"
            f"3. Handle missing key by returning HTTP 400 Bad Request with a clear field validation error response.{evidence_ref}"
        )
        code_example = (
            "# Proposed Python Fix for " + failure_pt + "\n"
            "user_id = request.json.get('user_id')\n"
            "if not user_id:\n"
            "    return jsonify({'error': 'Missing required parameter: user_id'}), 400"
        )
        prevention_tips = [
            "Use Pydantic or Marshmallow for strict request schema validation.",
            "Never use raw bracket dictionary lookups on unvalidated user input.",
            "Add automated test cases with incomplete JSON payloads."
        ]
    elif "connection" in exc_type.lower() or "sql" in exc_type.lower():
        actionable_fix = (
            f"1. Verify database pool configuration and network routing at {failure_pt}.\n"
            f"2. Wrap database query invocations with retry-on-failure backoff logic.\n"
            f"3. Ensure database connections and statements are closed in `finally` blocks or try-with-resources.{evidence_ref}"
        )
        code_example = (
            "// Proposed Retry & Connection Cleanup Fix\n"
            "try (Connection conn = dataSource.getConnection();\n"
            "     PreparedStatement stmt = conn.prepareStatement(query)) {\n"
            "    stmt.setQueryTimeout(5); // 5 sec timeout\n"
            "    return stmt.executeQuery();\n"
            "}"
        )
        prevention_tips = [
            "Implement connection pool health checks (e.g. HikariCP leakDetectionThreshold).",
            "Use exponential backoff retries for transient database disconnections.",
            "Set strict socket and read timeouts on external API clients."
        ]
    else:
        actionable_fix = (
            f"1. Investigate execution path at {failure_pt}.\n"
            f"2. Addressing root cause: {cause_hyp}.\n"
            f"3. Wrap potential failure block with structured try-catch exception handling.{evidence_ref}"
        )
        code_example = (
            "try {\n"
            "    // Safe execution block\n"
            "} catch (Exception e) {\n"
            "    logger.error(\"Operation failed at " + failure_pt + "\", e);\n"
            "    throw new ApplicationException(\"Processing failed\", e);\n"
            "}"
        )
        prevention_tips = [
            "Add comprehensive logging around risky external interactions.",
            "Ensure exception propagation includes root cause stack traces."
        ]

    return RemediationResult(
        actionable_fix=actionable_fix,
        code_example=code_example,
        prevention_tips=prevention_tips,
        used_fallback=True
    )

def run_remediation_agent(
    raw_text: str,
    cleaned_text: Optional[str] = None,
    triage: Optional[TriageAnalysisResult] = None,
    log_analysis: Optional[LogAnalysisResult] = None,
    root_cause: Optional[RootCauseAnalysisResult] = None,
    duplicates: Optional[DuplicateDetectionResult] = None
) -> RemediationResult:
    """
    Remediation Agent:
    Generates specific, actionable fix recommendations grounded in retrieved historical resolutions,
    the Root Cause Agent's findings, log diagnostics, and engineering best practices.
    
    Runs AFTER Root Cause & Duplicate Detection agents.
    """
    text_to_analyze = cleaned_text or raw_text

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _heuristic_remediation_fallback(text_to_analyze, triage, log_analysis, root_cause, duplicates)

    try:
        from langchain_core.prompts import PromptTemplate
        from langchain_core.output_parsers import JsonOutputParser

        if os.getenv("GEMINI_API_KEY"):
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=os.getenv("GEMINI_API_KEY"))
        else:
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(model="gpt-3.5-turbo", openai_api_key=os.getenv("OPENAI_API_KEY"))

        parser = JsonOutputParser(pydantic_object=RemediationResult)

        prompt = PromptTemplate(
            template=(
                "You are an expert Remediation & Fix Advisor AI Agent.\n"
                "Generate actionable, grounded fix recommendations for the following bug.\n"
                "Requirements:\n"
                "- Recommendations MUST directly address the Root Cause Hypothesis and Failure Point.\n"
                "- Ground recommendations in retrieved historical duplicate defect resolutions.\n"
                "- Provide an illustrative code refactoring snippet and regression prevention tips.\n\n"
                "Bug Report:\n{bug_text}\n\n"
                "Root Cause Hypothesis:\n{root_cause}\n\n"
                "Log Analysis:\n{log_analysis}\n\n"
                "Duplicate Resolution Evidence:\n{duplicate_evidence}\n\n"
                "{format_instructions}\n"
            ),
            input_variables=["bug_text", "root_cause", "log_analysis", "duplicate_evidence"],
            partial_variables={"format_instructions": parser.get_format_instructions()}
        )

        rc_str = root_cause.model_dump_json() if root_cause else "None"
        log_str = log_analysis.model_dump_json() if log_analysis else "None"
        dup_str = duplicates.model_dump_json() if duplicates else "None"

        chain = prompt | llm | parser
        res_dict = chain.invoke({
            "bug_text": text_to_analyze,
            "root_cause": rc_str,
            "log_analysis": log_str,
            "duplicate_evidence": dup_str
        })

        valid_keys = RemediationResult.model_fields.keys()
        res_dict = {k: v for k, v in res_dict.items() if k in valid_keys}
        res_dict["used_fallback"] = False
        return RemediationResult(**res_dict)

    except Exception as e:
        result = _heuristic_remediation_fallback(text_to_analyze, triage, log_analysis, root_cause, duplicates)
        result.actionable_fix = f"[LLM Fallback] {result.actionable_fix}"
        result.used_fallback = True
        return result
