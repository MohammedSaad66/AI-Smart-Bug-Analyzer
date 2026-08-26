import json
import os
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
SUBMISSIONS_FILE = DATA_DIR / "submissions.json"

# Pre-seeded diverse benchmark dataset across multiple programming languages & exception types
PRESEEDED_BENCHMARK_BUGS = [
    {
        "submission_id": "SUB-JAVA-NPE01",
        "title": "NullPointerException in Auth Filter Header Parsing",
        "cleaned_text": "java.lang.NullPointerException: Cannot invoke String.equals(Object) because tokenHeader is null at com.auth.UserAuthService.validateToken(UserAuthService.java:42) at com.api.SecurityFilter.doFilter(SecurityFilter.java:18)",
        "status": "resolved",
        "actual_fix": "Add explicit null check for Authorization header before calling string comparison method: if (tokenHeader != null && tokenHeader.startsWith('Bearer '))",
        "resolved_at": "2026-08-20T14:30:00Z",
        "submitted_at": "2026-08-20T10:15:00Z",
        "analysis": {
            "triage": {
                "severity": "High",
                "priority": "P1",
                "affected_component": "Authentication",
                "confidence_score": 0.95,
                "reasoning": "Uncaught NullPointerException in security filter causes HTTP 500 on unauthenticated requests.",
                "used_fallback": False
            },
            "log_analysis": {
                "exception_type": "NullPointerException",
                "failure_point": "UserAuthService.java:42",
                "affected_code_path": [
                    "com.auth.UserAuthService.validateToken(UserAuthService.java:42)",
                    "com.api.SecurityFilter.doFilter(SecurityFilter.java:18)"
                ],
                "error_summary": "NullPointer dereference on tokenHeader in UserAuthService",
                "used_fallback": False
            },
            "root_cause": {
                "cause_hypothesis": "Missing sanity validation for HTTP Authorization header when client submits request without Bearer token header.",
                "confidence_score": 0.92,
                "supporting_evidence": [
                    {
                        "bug_id": "HIST-AUTH-09",
                        "title": "Missing Bearer Token Validation in Filter",
                        "relevance": "Matches unhandled null header dereference pattern in API security filter."
                    }
                ],
                "used_fallback": False
            },
            "duplicate_detection": {
                "is_duplicate": False,
                "match_count": 0,
                "top_matches": [],
                "used_fallback": False
            },
            "remediation": {
                "actionable_fix": "Check tokenHeader for null before calling .equals() or .startsWith().",
                "code_example": "if (tokenHeader != null && tokenHeader.startsWith(\"Bearer \")) { ... }",
                "prevention_tips": [
                    "Use @NonNull annotations or Optional container types.",
                    "Add automated integration tests for unauthenticated endpoints."
                ],
                "used_fallback": False
            },
            "analyzed_at": "2026-08-20T10:15:00Z",
            "agent_status": "completed"
        }
    },
    {
        "submission_id": "SUB-PY-KEYERR02",
        "title": "KeyError 'user_id' in FastAPI JWT Token Decoder",
        "cleaned_text": "KeyError: 'user_id' File /app/services/jwt_decoder.py line 34 in decode_payload payload['user_id'] File /app/api/user_routes.py line 88 in get_current_user",
        "status": "resolved",
        "actual_fix": "Use payload.get('user_id') or payload.get('sub') with fallback validation instead of direct dictionary key indexing.",
        "resolved_at": "2026-08-21T11:00:00Z",
        "submitted_at": "2026-08-21T09:10:00Z",
        "analysis": {
            "triage": {
                "severity": "Medium",
                "priority": "P2",
                "affected_component": "Authentication",
                "confidence_score": 0.88,
                "reasoning": "Missing dictionary key in JWT payload causes unexpected crash during token validation.",
                "used_fallback": False
            },
            "log_analysis": {
                "exception_type": "KeyError",
                "failure_point": "jwt_decoder.py:34",
                "affected_code_path": [
                    "/app/services/jwt_decoder.py:34",
                    "/app/api/user_routes.py:88"
                ],
                "error_summary": "KeyError: 'user_id' during payload key access",
                "used_fallback": False
            },
            "root_cause": {
                "cause_hypothesis": "JWT tokens issued by external OAuth provider use 'sub' key instead of 'user_id', causing KeyError when accessing payload dictionary directly.",
                "confidence_score": 0.89,
                "supporting_evidence": [],
                "used_fallback": False
            },
            "duplicate_detection": {
                "is_duplicate": False,
                "match_count": 0,
                "top_matches": [],
                "used_fallback": False
            },
            "remediation": {
                "actionable_fix": "Use payload.get('user_id') or payload.get('sub') safely.",
                "code_example": "user_id = payload.get('user_id') or payload.get('sub')",
                "prevention_tips": [
                    "Avoid direct key access on unvalidated dictionaries.",
                    "Standardize JWT claim schema across auth services."
                ],
                "used_fallback": False
            },
            "analyzed_at": "2026-08-21T09:10:00Z",
            "agent_status": "completed"
        }
    },
    {
        "submission_id": "SUB-NODE-UNHANDLED03",
        "title": "UnhandledPromiseRejection in Node.js Database Connection Pool",
        "cleaned_text": "UnhandledPromiseRejectionWarning: Error: Connection pool exhausted at Pool.acquire (/app/node_modules/pg-pool/index.js:45:12) at async QueryRunner.connect (/app/dist/db/runner.js:102)",
        "status": "open",
        "actual_fix": None,
        "submitted_at": "2026-08-22T16:20:00Z",
        "analysis": {
            "triage": {
                "severity": "Critical",
                "priority": "P0",
                "affected_component": "Database",
                "confidence_score": 0.94,
                "reasoning": "Database pool exhaustion blocks all incoming API requests and causes node process to crash.",
                "used_fallback": False
            },
            "log_analysis": {
                "exception_type": "UnhandledPromiseRejection",
                "failure_point": "pg-pool/index.js:45",
                "affected_code_path": [
                    "/app/node_modules/pg-pool/index.js:45",
                    "/app/dist/db/runner.js:102"
                ],
                "error_summary": "Connection pool exhausted under high concurrent request load",
                "used_fallback": False
            },
            "root_cause": {
                "cause_hypothesis": "Database client connections are acquired inside try blocks without a corresponding client.release() in finally blocks, causing connection leakage.",
                "confidence_score": 0.91,
                "supporting_evidence": [],
                "used_fallback": False
            },
            "duplicate_detection": {
                "is_duplicate": False,
                "match_count": 0,
                "top_matches": [],
                "used_fallback": False
            },
            "remediation": {
                "actionable_fix": "Always wrap database client usage in try-finally and release connections.",
                "code_example": "const client = await pool.connect(); try { await client.query(...); } finally { client.release(); }",
                "prevention_tips": [
                    "Increase max database connection pool size if required.",
                    "Set connection release timeouts to prevent lingering active connections."
                ],
                "used_fallback": False
            },
            "analyzed_at": "2026-08-22T16:20:00Z",
            "agent_status": "completed"
        }
    },
    {
        "submission_id": "SUB-SQL-DEADLOCK04",
        "title": "PostgreSQL Deadlock Detected during Concurrent Transaction Updates",
        "cleaned_text": "ERROR: deadlock detected DETAIL: Process 14202 waits for ShareLock on transaction 88401; blocked by process 14205. Process 14205 waits for ExclusiveLock on tuple (42, 12) of relation 'orders'; blocked by process 14202.",
        "status": "resolved",
        "actual_fix": "Standardized table update locking order across payment and order processing worker routines.",
        "resolved_at": "2026-08-23T14:15:00Z",
        "submitted_at": "2026-08-23T11:00:00Z",
        "analysis": {
            "triage": {
                "severity": "High",
                "priority": "P1",
                "affected_component": "Database",
                "confidence_score": 0.92,
                "reasoning": "Deadlocks roll back active payment transactions under concurrent load.",
                "used_fallback": False
            },
            "log_analysis": {
                "exception_type": "DeadlockDetected",
                "failure_point": "relation 'orders'",
                "affected_code_path": [
                    "Process 14202 waits for ShareLock on transaction 88401",
                    "Process 14205 waits for ExclusiveLock on relation orders"
                ],
                "error_summary": "PostgreSQL deadlock between Process 14202 and Process 14205 on relation orders",
                "used_fallback": False
            },
            "root_cause": {
                "cause_hypothesis": "Inconsistent order of acquiring locks on rows in 'orders' and 'payments' tables across different worker threads.",
                "confidence_score": 0.90,
                "supporting_evidence": [],
                "used_fallback": False
            },
            "duplicate_detection": {
                "is_duplicate": False,
                "match_count": 0,
                "top_matches": [],
                "used_fallback": False
            },
            "remediation": {
                "actionable_fix": "Enforce strict, consistent locking order across all concurrent transactions.",
                "code_example": "SELECT * FROM orders WHERE id = :id FOR UPDATE; -- Always lock orders table first before payments table",
                "prevention_tips": [
                    "Keep transaction scopes short.",
                    "Use retry mechanisms with exponential backoff on deadlock errors."
                ],
                "used_fallback": False
            },
            "analyzed_at": "2026-08-23T11:00:00Z",
            "agent_status": "completed"
        }
    },
    {
        "submission_id": "SUB-GO-PANIC05",
        "title": "Go Runtime Panic: invalid memory address or nil pointer dereference",
        "cleaned_text": "panic: runtime error: invalid memory address or nil pointer dereference [signal SIGSEGV: segmentation violation code=0x1 addr=0x0 pc=0x6b4a21] goroutine 34 [running]: main.processRequest(0x0, 0x0) /app/server.go:67 +0x3b",
        "status": "open",
        "actual_fix": None,
        "submitted_at": "2026-08-24T08:45:00Z",
        "analysis": {
            "triage": {
                "severity": "Critical",
                "priority": "P0",
                "affected_component": "API Gateway",
                "confidence_score": 0.93,
                "reasoning": "Go runtime panic crashes the HTTP server process.",
                "used_fallback": False
            },
            "log_analysis": {
                "exception_type": "NilPointerDereference",
                "failure_point": "server.go:67",
                "affected_code_path": [
                    "/app/server.go:67"
                ],
                "error_summary": "Go SIGSEGV nil pointer dereference in main.processRequest",
                "used_fallback": False
            },
            "root_cause": {
                "cause_hypothesis": "Pointer parameter passed to processRequest function is nil when request body decoding fails.",
                "confidence_score": 0.91,
                "supporting_evidence": [],
                "used_fallback": False
            },
            "duplicate_detection": {
                "is_duplicate": False,
                "match_count": 0,
                "top_matches": [],
                "used_fallback": False
            },
            "remediation": {
                "actionable_fix": "Add nil pointer check before accessing struct fields inside processRequest.",
                "code_example": "if req == nil { return fmt.Errorf(\"request object is nil\") }",
                "prevention_tips": [
                    "Use recover() middleware to prevent process crashes on panic.",
                    "Verify nil checks on all struct pointer arguments."
                ],
                "used_fallback": False
            },
            "analyzed_at": "2026-08-24T08:45:00Z",
            "agent_status": "completed"
        }
    }
]

def _ensure_storage():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not SUBMISSIONS_FILE.exists():
        with open(SUBMISSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(PRESEEDED_BENCHMARK_BUGS, f, indent=2)

def load_submissions() -> List[Dict[str, Any]]:
    _ensure_storage()
    try:
        with open(SUBMISSIONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[Submission Store] Error reading {SUBMISSIONS_FILE}: {e}")
        return list(PRESEEDED_BENCHMARK_BUGS)

def save_submissions(submissions: List[Dict[str, Any]]) -> None:
    _ensure_storage()
    with open(SUBMISSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(submissions, f, indent=2)

def add_submission(submission_data: Dict[str, Any]) -> Dict[str, Any]:
    submissions = load_submissions()
    sid = submission_data.get("submission_id")
    if not sid:
        sid = f"SUB-{uuid.uuid4().hex[:8].upper()}"
        submission_data["submission_id"] = sid

    if "status" not in submission_data:
        submission_data["status"] = "open"
    if "submitted_at" not in submission_data:
        submission_data["submitted_at"] = datetime.now(timezone.utc).isoformat()

    # Insert at beginning
    submissions.insert(0, submission_data)
    save_submissions(submissions)
    return submission_data

def get_submission_by_id(submission_id: str) -> Optional[Dict[str, Any]]:
    submissions = load_submissions()
    for sub in submissions:
        if sub.get("submission_id") == submission_id:
            return sub
    return None

def mark_submission_resolved(submission_id: str, actual_fix: str) -> Optional[Dict[str, Any]]:
    submissions = load_submissions()
    updated = None
    for sub in submissions:
        if sub.get("submission_id") == submission_id:
            sub["status"] = "resolved"
            sub["actual_fix"] = actual_fix
            sub["resolved_at"] = datetime.now(timezone.utc).isoformat()
            updated = sub
            break

    if updated:
        save_submissions(submissions)
    return updated
