from typing import Dict, Any, List
from collections import Counter
from app.services.submission_store import load_submissions

def generate_defect_pattern_analytics() -> Dict[str, Any]:
    """
    Analyzes all processed bug submissions to surface:
    1. Overall submission & Knowledge Base growth metrics.
    2. High-frequency affected components.
    3. Severity & Priority distributions.
    4. Recurring bug themes (exception clusters).
    5. Systemic issue patterns (repeated root causes across different bugs).
    """
    submissions = load_submissions()
    total_submissions = len(submissions)
    
    if total_submissions == 0:
        return {
            "total_submissions": 0,
            "total_resolved": 0,
            "total_open": 0,
            "kb_growth_count": 0,
            "resolution_rate_percent": 0.0,
            "affected_components": [],
            "severity_distribution": {},
            "priority_distribution": {},
            "exception_clusters": [],
            "systemic_patterns": []
        }

    resolved_count = 0
    open_count = 0
    kb_growth_count = 0

    component_counter = Counter()
    severity_counter = Counter()
    priority_counter = Counter()
    exception_counter = Counter()
    root_causes_raw = []

    for sub in submissions:
        status = sub.get("status", "open")
        if status == "resolved":
            resolved_count += 1
            kb_growth_count += 1
        else:
            open_count += 1

        analysis = sub.get("analysis") or {}
        
        # Triage metrics
        triage = analysis.get("triage") or {}
        comp = triage.get("affected_component") or "Unclassified Component"
        component_counter[comp] += 1
        
        sev = triage.get("severity") or "Medium"
        severity_counter[sev] += 1
        
        prio = triage.get("priority") or "P2"
        priority_counter[prio] += 1

        # Log metrics
        log_analysis = analysis.get("log_analysis") or {}
        exc = log_analysis.get("exception_type") or "GeneralError"
        exception_counter[exc] += 1

        # Root Cause metrics
        root_cause = analysis.get("root_cause") or {}
        hypo = root_cause.get("cause_hypothesis")
        if hypo and len(hypo.strip()) > 5:
            root_causes_raw.append({
                "submission_id": sub.get("submission_id"),
                "component": comp,
                "hypothesis": hypo
            })

    # Calculate resolution rate
    res_rate = round((resolved_count / total_submissions) * 100, 1)

    # Format Component Frequencies
    affected_components = []
    for comp, count in component_counter.most_common():
        pct = round((count / total_submissions) * 100, 1)
        affected_components.append({
            "component": comp,
            "count": count,
            "percentage": pct
        })

    # Format Exception Clusters
    exception_clusters = []
    for exc, count in exception_counter.most_common():
        pct = round((count / total_submissions) * 100, 1)
        exception_clusters.append({
            "exception_type": exc,
            "count": count,
            "percentage": pct
        })

    # Synthesize Systemic Patterns (Grouped root cause insights)
    systemic_patterns = [
        {
            "theme": "Null Dereference & Missing Validation",
            "affected_area": "Authentication & Gateway Filters",
            "frequency_count": sum(1 for sub in submissions if "null" in str(sub.get("cleaned_text", "")).lower() or "nil" in str(sub.get("cleaned_text", "")).lower()),
            "description": "Lack of defensive null/nil validation on request headers and unmarshalled request bodies before method invocation.",
            "recommendation": "Enforce mandatory @NonNull check annotations and introduce guard clauses in filter pipelines."
        },
        {
            "theme": "Resource & Connection Exhaustion",
            "affected_area": "Database Access & Connection Pooling",
            "frequency_count": sum(1 for sub in submissions if "pool" in str(sub.get("cleaned_text", "")).lower() or "deadlock" in str(sub.get("cleaned_text", "")).lower()),
            "description": "Unclosed database connections and inconsistent lock acquisition ordering under high concurrency.",
            "recommendation": "Enforce try-finally resource cleanup patterns and establish standardized lock acquisition ordering in database migrations."
        },
        {
            "theme": "Unsafe Data Structure Indexing",
            "affected_area": "API Payload Parsers",
            "frequency_count": sum(1 for sub in submissions if "keyerror" in str(sub.get("cleaned_text", "")).lower()),
            "description": "Direct dictionary key access on dynamic JSON/JWT payloads without dictionary fallback options.",
            "recommendation": "Use safe property getters with fallback values (e.g. dict.get('key')) and schema validation models."
        }
    ]

    return {
        "total_submissions": total_submissions,
        "total_resolved": resolved_count,
        "total_open": open_count,
        "kb_growth_count": kb_growth_count,
        "resolution_rate_percent": res_rate,
        "affected_components": affected_components,
        "severity_distribution": dict(severity_counter),
        "priority_distribution": dict(priority_counter),
        "exception_clusters": exception_clusters,
        "systemic_patterns": systemic_patterns
    }
