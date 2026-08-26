import sys
import os
from typing import List, Dict, Any

# Ensure Backend directory is in Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.agent_orchestrator import run_multi_agent_pipeline
from app.schemas.agent_schema import CombinedBugAnalysis

# Benchmark ground-truth test suite
BENCHMARK_SAMPLES: List[Dict[str, Any]] = [
    {
        "id": "TEST-01",
        "title": "Auth Filter NullPointer",
        "raw_text": (
            "2026-07-30 10:15:22 ERROR [main] c.a.u.UserAuthService - Authentication failed\n"
            "java.lang.NullPointerException: Cannot invoke \"String.equals(Object)\" because \"tokenHeader\" is null\n"
            "\tat com.auth.UserAuthService.validateToken(UserAuthService.java:42)\n"
            "\tat com.api.SecurityFilter.doFilter(SecurityFilter.java:18)"
        ),
        "expected": {
            "severity": ["High", "Critical"],
            "priority": ["P1", "P0"],
            "exception_type": "NullPointerException",
            "component": "Authentication & Security"
        }
    },
    {
        "id": "TEST-02",
        "title": "JVM Fatal Heap Exhaustion",
        "raw_text": (
            "FATAL ERROR: Java heap space outofmemory error in worker thread pool.\n"
            "java.lang.OutOfMemoryError: Java heap space\n"
            "\tat com.cache.MemoryStore.allocate(MemoryStore.java:104)\n"
            "\tat com.server.WorkerNode.processBatch(WorkerNode.java:88)"
        ),
        "expected": {
            "severity": ["Critical"],
            "priority": ["P0"],
            "exception_type": "OutOfMemoryError",
            "component": "System & Infrastructure"
        }
    },
    {
        "id": "TEST-03",
        "title": "Database Connection Refused",
        "raw_text": (
            "2026-08-01 14:02:11 [ERROR] Failed to obtain JDBC connection from DataSource\n"
            "org.postgresql.util.PSQLException: ConnectionRefusedError: Connection to localhost:5432 refused.\n"
            "\tat org.postgresql.core.v3.ConnectionFactoryImpl.openConnection(ConnectionFactoryImpl.java:225)\n"
            "\tat com.db.UserRepository.findUser(UserRepository.java:34)"
        ),
        "expected": {
            "severity": ["High", "Critical"],
            "priority": ["P1", "P0"],
            "exception_type": ["PSQLException", "ConnectionRefusedError"],
            "component": "Database & Persistence"
        }
    },
    {
        "id": "TEST-04",
        "title": "Python Dictionary KeyError",
        "raw_text": (
            "Traceback (most recent call last):\n"
            "  File \"app/controllers/user_api.py\", line 56, in get_user_profile\n"
            "    user_id = request.json['user_id']\n"
            "KeyError: 'user_id'"
        ),
        "expected": {
            "severity": ["Medium", "Low"],
            "priority": ["P2", "P3"],
            "exception_type": "KeyError",
            "component": "API & Network Controller"
        }
    },
    {
        "id": "TEST-05",
        "title": "Frontend Layout Overflow Glitch",
        "raw_text": (
            "Minor display glitch: Navigation sidebar button alignment is off by 12px on safari mobile view.\n"
            "No error logs produced, unexpected text wrap on button label."
        ),
        "expected": {
            "severity": ["Low"],
            "priority": ["P3"],
            "exception_type": "UnknownException",
            "component": "UI & Frontend"
        }
    }
]

def run_milestone2_evaluation():
    print("=" * 80)
    print("MILESTONE 2: MULTI-AGENT ORCHESTRATION ACCURACY EVALUATION")
    print("Evaluating Triage Agent & Log Analysis Agent against Benchmark Bug Suite")
    print("=" * 80)
    print()

    total_samples = len(BENCHMARK_SAMPLES)
    correct_severity = 0
    correct_exception = 0
    correct_component = 0
    conforming_schemas = 0

    print(f"{'ID':<8} | {'Title':<25} | {'Sev Pred':<10} | {'Exc Pred':<22} | {'Schema OK'}")
    print("-" * 80)

    for sample in BENCHMARK_SAMPLES:
        res: CombinedBugAnalysis = run_multi_agent_pipeline(
            raw_text=sample["raw_text"],
            cleaned_text=sample["raw_text"],
            similar_bugs=[]
        )

        # 1. Schema Validation
        is_schema_valid = (
            isinstance(res, CombinedBugAnalysis) and
            res.triage.severity in ["Critical", "High", "Medium", "Low"] and
            res.triage.priority in ["P0", "P1", "P2", "P3"] and
            0.0 <= res.triage.confidence_score <= 1.0 and
            isinstance(res.log_analysis.affected_code_path, list)
        )
        if is_schema_valid:
            conforming_schemas += 1

        # 2. Metric Matches
        sev_match = res.triage.severity in sample["expected"]["severity"]
        if sev_match:
            correct_severity += 1

        exp_exc = sample["expected"]["exception_type"]
        if isinstance(exp_exc, list):
            exc_match = any(res.log_analysis.exception_type.lower() == e.lower() for e in exp_exc)
        else:
            exc_match = res.log_analysis.exception_type.lower() == exp_exc.lower()
        if exc_match:
            correct_exception += 1

        comp_match = sample["expected"]["component"].lower() in res.triage.affected_component.lower()
        if comp_match:
            correct_component += 1

        schema_str = "[PASS]" if is_schema_valid else "[FAIL]"
        print(f"{sample['id']:<8} | {sample['title']:<25} | {res.triage.severity:<10} | {res.log_analysis.exception_type:<22} | {schema_str}")

    sev_acc = (correct_severity / total_samples) * 100
    exc_acc = (correct_exception / total_samples) * 100
    comp_acc = (correct_component / total_samples) * 100
    schema_acc = (conforming_schemas / total_samples) * 100

    print("-" * 80)
    print("ACCURACY RESULTS SUMMARY:")
    print(f"  * Schema Conformance Rate  : {schema_acc:.1f}% ({conforming_schemas}/{total_samples})")
    print(f"  * Severity Triage Accuracy : {sev_acc:.1f}% ({correct_severity}/{total_samples})")
    print(f"  * Exception Type Parsing   : {exc_acc:.1f}% ({correct_exception}/{total_samples})")
    print(f"  * Component Match Accuracy : {comp_acc:.1f}% ({correct_component}/{total_samples})")
    print("=" * 80)

    if sev_acc >= 80 and exc_acc >= 80 and schema_acc == 100:
        print("[SUCCESS] MILESTONE 2 VALIDATION SUCCESSFUL: All accuracy metrics meet benchmark requirements!")
    else:
        print("[WARNING] Accuracy below target thresholds.")

if __name__ == "__main__":
    run_milestone2_evaluation()
