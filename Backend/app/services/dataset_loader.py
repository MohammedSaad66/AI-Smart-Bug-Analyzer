import os
import glob
from typing import List, Dict, Any
from app.config import KAGGLE_DATASET_NAME
from app.services.cleaner import clean_bug_text
from app.services.vector_store import create_or_update_faiss_index, is_faiss_index_present

# Fallback dataset if kagglehub is offline or not configured
FALLBACK_BUG_REPORTS = [
    {
        "bug_id": "HIST-101",
        "title": "NullPointerException in UserAuthService during JWT Token Validation",
        "description": "java.lang.NullPointerException: Cannot invoke String.equals(Object) because tokenHeader is null at com.auth.UserAuthService.validateToken(UserAuthService.java:42) at com.api.Filter.doFilter(Filter.java:18)",
        "component": "Authentication",
        "severity": "High"
    },
    {
        "bug_id": "HIST-102",
        "title": "Database Connection Pool Exhaustion under Concurrent API Load",
        "description": "HikariPool-1 - Connection is not available, request timed out after 30000ms. Active connections: 10/10. Possible connection leak in TransactionController.java",
        "component": "Database",
        "severity": "Critical"
    },
    {
        "bug_id": "HIST-103",
        "title": "Out of Memory Error (OOM) during Large PDF Export Batch Job",
        "description": "java.lang.OutOfMemoryError: Java heap space at java.base/java.util.Arrays.copyOf at com.pdf.Exporter.generateBatchPdf(Exporter.java:115)",
        "component": "Export Engine",
        "severity": "Medium"
    },
    {
        "bug_id": "HIST-104",
        "title": "CORS preflight request blocked on frontend POST submission",
        "description": "Access to XMLHttpRequest at 'http://localhost:8000/api' from origin 'http://localhost:3000' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header present",
        "component": "API Gateway",
        "severity": "Low"
    },
    {
        "bug_id": "HIST-105",
        "title": "Async Task Queue Worker deadlock during Redis reconnect",
        "description": "redis.exceptions.ConnectionError: Connection closed by server. Worker thread #3 deadlocked waiting for retry mutex.",
        "component": "Background Worker",
        "severity": "High"
    }
]

def load_and_index_kaggle_dataset(sample_limit: int = 500, force_reindex: bool = False) -> Dict[str, Any]:
    """
    Downloads the Kaggle software-bug-reports dataset via kagglehub,
    preprocesses records, builds documents, and creates/updates the FAISS index.
    
    If downloading fails (e.g. network/credentials), falls back gracefully to curated historical samples.
    """
    if is_faiss_index_present() and not force_reindex:
        return {
            "status": "already_indexed",
            "message": "FAISS index already exists on disk. Skipping re-indexing.",
            "indexed_count": sample_limit,
            "source": "Existing FAISS Index",
            "index_ready": True
        }

    from langchain_core.documents import Document
    documents: List[Any] = []
    source_used = "Kaggle Dataset"

    try:
        import pandas as pd
        import kagglehub
        print(f"[Dataset Loader] Downloading Kaggle dataset '{KAGGLE_DATASET_NAME}'...")
        path = kagglehub.dataset_download(KAGGLE_DATASET_NAME)
        print(f"[Dataset Loader] Downloaded to: {path}")

        # Find CSV files in downloaded directory
        csv_files = glob.glob(os.path.join(path, "**", "*.csv"), recursive=True)
        if csv_files:
            try:
                df = pd.read_csv(csv_files[0], sep=';', on_bad_lines='skip')
            except Exception:
                df = pd.read_csv(csv_files[0], on_bad_lines='skip')
            print(f"[Dataset Loader] Loaded CSV with {len(df)} rows. Columns: {list(df.columns)}")

            # Auto-detect relevant text column names (including 'sd' for short description, 'bugid' for ID)
            lower_cols = [c.lower() for c in df.columns]
            text_col_name = next((col for col in ['sd', 'description', 'summary', 'text', 'bug_report', 'short_desc'] if col in lower_cols), lower_cols[0])
            id_col_name = next((col for col in ['bugid', 'bug_id', 'id', 'issue_id'] if col in lower_cols), None)

            # Match exact original column names
            text_col = df.columns[lower_cols.index(text_col_name)]
            id_col = df.columns[lower_cols.index(id_col_name)] if id_col_name else None

            # Limit rows for faster embedding on CPU during initial setup
            sample_df = df.head(sample_limit)

            for idx, row in sample_df.iterrows():
                raw_desc = str(row[text_col])
                cleaned_desc = clean_bug_text(raw_desc)
                if len(cleaned_desc) < 5:
                    continue

                bug_id = str(row[id_col]) if id_col and pd.notna(row[id_col]) else f"KAGGLE-{idx+1}"
                title = str(row[text_col])[:120] if pd.notna(row[text_col]) else f"Bug Report #{idx+1}"

                doc = Document(
                    page_content=cleaned_desc,
                    metadata={
                        "bug_id": bug_id,
                        "title": title,
                        "source": "kagglehub"
                    }
                )
                documents.append(doc)

    except Exception as e:
        print(f"[Dataset Loader Warning] Kaggle dataset download skipped/failed: {e}")
        print("[Dataset Loader] Using fallback historical dataset samples.")
        source_used = "Fallback Sample Dataset"

    # Use fallback documents if Kaggle dataset couldn't be parsed or yielded 0 documents
    if not documents:
        for item in FALLBACK_BUG_REPORTS:
            cleaned = clean_bug_text(item["title"] + "\n" + item["description"])
            doc = Document(
                page_content=cleaned,
                metadata={
                    "bug_id": item["bug_id"],
                    "title": item["title"],
                    "component": item["component"],
                    "severity": item["severity"],
                    "source": "fallback"
                }
            )
            documents.append(doc)

    # Index into FAISS
    vector_store = create_or_update_faiss_index(documents)

    return {
        "status": "success",
        "indexed_count": len(documents),
        "source": source_used,
        "index_ready": True
    }

# TODO (Milestone 2): Add incremental dataset updating without re-indexing existing items.
