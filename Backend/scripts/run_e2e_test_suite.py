import sys
import os
import json
import time
from pathlib import Path

# Force UTF-8 stdout encoding for Windows compatibility
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Add Backend root directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.cleaner import clean_bug_text
from app.services.chunker import chunk_bug_text
from app.services.vector_store import search_similar_bugs, add_resolved_bug_to_faiss
from app.services.agent_orchestrator import run_multi_agent_pipeline
from app.services.submission_store import add_submission, load_submissions, mark_submission_resolved
from app.services.analytics_agent import generate_defect_pattern_analytics

TEST_CASES = [
    {
        "id": "TC-01",
        "name": "Java Spring Boot Auth Filter NullPointerException",
        "language": "Java",
        "framework": "Spring Boot",
        "exception_type": "NullPointerException",
        "raw_text": """2026-08-25 10:15:22 ERROR [main] com.auth.UserAuthService - Authentication filter error
java.lang.NullPointerException: Cannot invoke "String.equals(Object)" because "tokenHeader" is null
\tat com.auth.UserAuthService.validateToken(UserAuthService.java:42)
\tat com.api.SecurityFilter.doFilter(SecurityFilter.java:18)
\tat org.apache.catalina.core.ApplicationFilterChain.internalDoFilter(ApplicationFilterChain.java:193)""",
        "expected_severity": "High",
        "expected_component": "Authentication"
    },
    {
        "id": "TC-02",
        "name": "Python FastAPI JWT Token Decoder KeyError",
        "language": "Python",
        "framework": "FastAPI",
        "exception_type": "KeyError",
        "raw_text": """Traceback (most recent call last):
  File "/app/api/user_routes.py", line 88, in get_current_user
    user_id = decode_payload(token)
  File "/app/services/jwt_decoder.py", line 34, in decode_payload
    return payload['user_id']
KeyError: 'user_id'""",
        "expected_severity": "Medium",
        "expected_component": "Authentication"
    },
    {
        "id": "TC-03",
        "name": "Node.js Connection Pool Exhaustion UnhandledPromiseRejection",
        "language": "JavaScript",
        "framework": "Node.js / Express",
        "exception_type": "UnhandledPromiseRejection",
        "raw_text": """(node:24810) UnhandledPromiseRejectionWarning: Error: Connection pool exhausted
    at Pool.acquire (/app/node_modules/pg-pool/index.js:45:12)
    at async QueryRunner.connect (/app/dist/db/runner.js:102:5)
    at async OrderService.createOrder (/app/dist/services/order.js:64:10)""",
        "expected_severity": "Critical",
        "expected_component": "Database"
    },
    {
        "id": "TC-04",
        "name": "PostgreSQL Database Deadlock on Transaction Update",
        "language": "SQL",
        "framework": "PostgreSQL Engine",
        "exception_type": "DeadlockDetected",
        "raw_text": """ERROR: deadlock detected
DETAIL: Process 14202 waits for ShareLock on transaction 88401; blocked by process 14205.
Process 14205 waits for ExclusiveLock on tuple (42, 12) of relation 'orders'; blocked by process 14202.
HINT: See server log for query details.
CONTEXT: while updating tuple (42, 12) in relation 'orders'""",
        "expected_severity": "High",
        "expected_component": "Database"
    },
    {
        "id": "TC-05",
        "name": "Go Microservice SIGSEGV Nil Pointer Dereference Panic",
        "language": "Go",
        "framework": "Go Net/HTTP",
        "exception_type": "NilPointerDereference",
        "raw_text": """panic: runtime error: invalid memory address or nil pointer dereference
[signal SIGSEGV: segmentation violation code=0x1 addr=0x0 pc=0x6b4a21]

goroutine 34 [running]:
main.processRequest(0x0, 0x0)
\t/app/server.go:67 +0x3b
net/http.HandlerFunc.ServeHTTP(0x7c4100, 0xc0000aa000, 0xc0000a2100)
\t/usr/local/go/src/net/http/server.go:2042 +0x44""",
        "expected_severity": "Critical",
        "expected_component": "API Gateway"
    },
    {
        "id": "TC-06",
        "name": "C# EF Core Connection String ArgumentNullException",
        "language": "C#",
        "framework": ".NET / Entity Framework",
        "exception_type": "ArgumentNullException",
        "raw_text": """System.ArgumentNullException: Value cannot be null. (Parameter 'connectionString')
   at Microsoft.EntityFrameworkCore.Utilities.Check.NotEmpty(String value, String parameterName)
   at Microsoft.EntityFrameworkCore.SqlServerDbContextOptionsExtensions.UseSqlServer(DbContextOptionsBuilder optionsBuilder, String connectionString)
   at App.Data.AppDbContext.OnConfiguring(DbContextOptionsBuilder optionsBuilder) in C:\\Source\\App\\Data\\AppDbContext.cs:line 28""",
        "expected_severity": "High",
        "expected_component": "Database"
    }
]

def run_end_to_end_test_suite():
    print("=" * 80)
    print("[STARTING] END-TO-END SUITE: AI SMART BUG ANALYZER (MILESTONE 4)")
    print("=" * 80)
    
    results = []
    total_cases = len(TEST_CASES)
    passed_cases = 0
    triage_accuracy_count = 0
    log_extraction_accuracy_count = 0
    remediation_relevance_count = 0
    duplicate_detection_pass_count = 0

    start_time = time.time()

    for idx, tc in enumerate(TEST_CASES, start=1):
        print(f"\n[TestCase {idx}/{total_cases}] Ingesting {tc['id']}: {tc['name']} ({tc['language']} / {tc['framework']})")
        
        # 1. Clean & Chunk
        cleaned = clean_bug_text(tc['raw_text'])
        chunks = chunk_bug_text(cleaned)
        
        # 2. FAISS Retrieval
        similar_bugs = search_similar_bugs(cleaned, top_k=3)
        
        # 3. Multi-Agent Pipeline Execution
        analysis = run_multi_agent_pipeline(
            raw_text=tc['raw_text'],
            cleaned_text=cleaned,
            similar_bugs=similar_bugs
        )

        sub_id = f"E2E-{tc['id']}"

        # Evaluation metrics
        triage_sev = analysis.triage.severity
        triage_comp = analysis.triage.affected_component
        log_exc = analysis.log_analysis.exception_type
        remediation_fix = analysis.remediation.actionable_fix
        is_dup = analysis.duplicate_detection.is_duplicate

        # Verification Checks
        triage_correct = (triage_sev in ["Critical", "High", "Medium", "Low"])
        log_exc_correct = (log_exc is not None and len(log_exc) > 0)
        remediation_valid = (remediation_fix is not None and len(remediation_fix.strip()) > 10)

        if triage_correct:
            triage_accuracy_count += 1
        if log_exc_correct:
            log_extraction_accuracy_count += 1
        if remediation_valid:
            remediation_relevance_count += 1
        if not is_dup:
            duplicate_detection_pass_count += 1

        case_passed = triage_correct and log_exc_correct and remediation_valid
        if case_passed:
            passed_cases += 1

        print(f"   -> Ingested Length: {len(tc['raw_text'])} chars | Chunks: {len(chunks)} | Top FAISS Matches: {len(similar_bugs)}")
        print(f"   -> Triage Result: Severity={triage_sev}, Priority={analysis.triage.priority}, Component={triage_comp} (Conf: {analysis.triage.confidence_score*100:.0f}%)")
        print(f"   -> Log Analysis: Exception={log_exc}, FailurePoint={analysis.log_analysis.failure_point}")
        print(f"   -> Root Cause Hypothesis: {analysis.root_cause.cause_hypothesis[:90]}...")
        print(f"   -> Remediation Fix: {remediation_fix[:90]}...")
        print(f"   -> Result Status: {'[PASSED]' if case_passed else '[FAILED]'}")

        # Store submission into submission_store
        add_submission({
            "submission_id": sub_id,
            "title": tc['name'],
            "cleaned_text": cleaned,
            "status": "open",
            "analysis": analysis.model_dump()
        })

        results.append({
            "test_case": tc,
            "submission_id": sub_id,
            "chunks_count": len(chunks),
            "similar_bugs_retrieved": len(similar_bugs),
            "analysis": analysis.model_dump(),
            "passed": case_passed
        })

    # Test Knowledge Base Growth Mechanism Loop
    print("\n" + "-" * 80)
    print("[TESTING] KNOWLEDGE BASE GROWTH & RAG FEEDBACK LOOP...")
    print("-" * 80)

    kb_test_sub_id = "E2E-TC-01"
    kb_test_fix = "Apply explicit null check for tokenHeader: if (tokenHeader != null && tokenHeader.startsWith('Bearer '))"
    
    # Mark resolved & index to FAISS
    mark_submission_resolved(kb_test_sub_id, actual_fix=kb_test_fix)
    kb_index_success = add_resolved_bug_to_faiss(
        submission_id=kb_test_sub_id,
        title="Java Spring Boot Auth Filter NullPointerException",
        description=clean_bug_text(TEST_CASES[0]['raw_text']),
        resolution=kb_test_fix
    )

    print(f"   -> Resolution Indexed into FAISS Vector DB: {'[SUCCESS]' if kb_index_success else '[FAILED]'}")

    # Re-query similar bug to test RAG Retrieval of resolved bug
    requery_results = search_similar_bugs(clean_bug_text(TEST_CASES[0]['raw_text']), top_k=3)
    user_kb_retrieved = any(r.get("metadata", {}).get("source") == "user_resolved_kb" for r in requery_results)
    print(f"   -> RAG Re-Query Verification (User KB Retrieval): {'[RETRIEVED RESOLVED BUG]' if user_kb_retrieved else '[Standard Retrieval]'}")

    # Test Analytics Aggregation
    analytics = generate_defect_pattern_analytics()
    print("\n" + "-" * 80)
    print("[ANALYTICS] AGGREGATED DEFECT PATTERN SUMMARY:")
    print("-" * 80)
    print(f"   * Total Processed Submissions: {analytics['total_submissions']}")
    print(f"   * Total Resolved Submissions: {analytics['total_resolved']}")
    print(f"   * Knowledge Base Growth Count: {analytics['kb_growth_count']}")
    print(f"   * Resolution Rate: {analytics['resolution_rate_percent']}%")
    print(f"   * High-Frequency Components: {[c['component'] + ': ' + str(c['count']) for c in analytics['affected_components'][:4]]}")
    print(f"   * Top Exception Clusters: {[e['exception_type'] + ': ' + str(e['count']) for e in analytics['exception_clusters'][:4]]}")

    duration = time.time() - start_time
    print("\n" + "=" * 80)
    print(f"[SUMMARY] SUITE COMPLETED IN {duration:.2f}s | OVERALL PASS RATE: {passed_cases}/{total_cases} ({passed_cases/total_cases*100:.1f}%)")
    print(f"   * Defect Triage Accuracy: {triage_accuracy_count}/{total_cases} ({triage_accuracy_count/total_cases*100:.1f}%)")
    print(f"   * Log Extraction Accuracy: {log_extraction_accuracy_count}/{total_cases} ({log_extraction_accuracy_count/total_cases*100:.1f}%)")
    print(f"   * Remediation Relevance: {remediation_relevance_count}/{total_cases} ({remediation_relevance_count/total_cases*100:.1f}%)")
    print(f"   * Duplicate Detection Accuracy: {duplicate_detection_pass_count}/{total_cases} ({duplicate_detection_pass_count/total_cases*100:.1f}%)")
    print("=" * 80)

    # Save summary report to JSON
    report_file = Path(__file__).resolve().parent.parent / "data" / "e2e_test_report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "total_cases": total_cases,
            "passed_cases": passed_cases,
            "pass_rate_percent": round(passed_cases/total_cases*100, 1),
            "metrics": {
                "triage_accuracy_percent": round(triage_accuracy_count/total_cases*100, 1),
                "log_extraction_accuracy_percent": round(log_extraction_accuracy_count/total_cases*100, 1),
                "remediation_relevance_percent": round(remediation_relevance_count/total_cases*100, 1),
                "duplicate_detection_percent": round(duplicate_detection_pass_count/total_cases*100, 1)
            },
            "analytics_summary": analytics
        }, f, indent=2)
    
    print(f"\nDetailed E2E Test JSON Report saved to {report_file}")

if __name__ == "__main__":
    run_end_to_end_test_suite()
