import os
from typing import List, Dict, Any, Optional, TYPE_CHECKING
from app.config import FAISS_INDEX_DIR, DEFAULT_TOP_K
from app.services.embedder import get_embedding_model

if TYPE_CHECKING:
    from langchain_community.vectorstores import FAISS
    from langchain_core.documents import Document

INDEX_NAME = "bug_reports_faiss"

_cached_vector_store = None

def is_faiss_index_present() -> bool:
    """Checks whether a local FAISS index exists on disk."""
    faiss_file = FAISS_INDEX_DIR / f"{INDEX_NAME}.faiss"
    pkl_file = FAISS_INDEX_DIR / f"{INDEX_NAME}.pkl"
    return faiss_file.exists() and pkl_file.exists()

def load_faiss_index(force_reload: bool = False) -> Optional[Any]:
    """Loads FAISS vector store from local disk if present. Caches instance in memory."""
    global _cached_vector_store
    if _cached_vector_store is not None and not force_reload:
        return _cached_vector_store

    if not is_faiss_index_present():
        return None
    try:
        from langchain_community.vectorstores import FAISS
        embeddings = get_embedding_model()
        _cached_vector_store = FAISS.load_local(
            folder_path=str(FAISS_INDEX_DIR),
            embeddings=embeddings,
            index_name=INDEX_NAME,
            allow_dangerous_deserialization=True  # Trusted local cache
        )
        return _cached_vector_store
    except Exception as e:
        print(f"[Warning] Failed to load FAISS index: {e}")
        return _cached_vector_store

def create_or_update_faiss_index(documents: List[Any]) -> Any:
    """
    Creates a new FAISS index or updates existing one with new documents,
    and persists it to disk.
    """
    global _cached_vector_store
    from langchain_community.vectorstores import FAISS
    embeddings = get_embedding_model()
    existing_store = load_faiss_index()
    
    if existing_store is not None:
        existing_store.add_documents(documents)
        vector_store = existing_store
    else:
        vector_store = FAISS.from_documents(documents, embeddings)
        
    # Save to local disk and update cache
    vector_store.save_local(folder_path=str(FAISS_INDEX_DIR), index_name=INDEX_NAME)
    _cached_vector_store = vector_store
    return vector_store

def search_similar_bugs(query_text: str, top_k: int = DEFAULT_TOP_K) -> List[Dict[str, Any]]:
    """
    Queries the FAISS vector store for top-k similar historical bug reports.
    
    Returns a list of dicts with bug_id, title, description, similarity_score, metadata.
    """
    vector_store = load_faiss_index()
    if vector_store is None:
        # Fallback if vector store has not been indexed yet
        return []
        
    # Perform similarity search with distance scores
    # Note: similarity_search_with_score in FAISS returns L2 distance (lower distance = higher similarity)
    results_with_scores = vector_store.similarity_search_with_score(query_text, k=top_k)
    
    similar_bugs = []
    for doc, score in results_with_scores:
        # Convert L2 distance score to normalized similarity score (0 to 1) for user display
        normalized_score = round(1.0 / (1.0 + float(score)), 4)
        
        metadata = doc.metadata or {}
        similar_bugs.append({
            "bug_id": str(metadata.get("bug_id", "HIST-UNKNOWN")),
            "title": str(metadata.get("title", "Historical Bug Report")),
            "description": doc.page_content,
            "similarity_score": normalized_score,
            "metadata": metadata
        })
    
    print(f"[FAISS RAG Debug] Retrieved {len(similar_bugs)} top matches for query. Scores: {[b['similarity_score'] for b in similar_bugs]}", flush=True)
    return similar_bugs

def add_resolved_bug_to_faiss(submission_id: str, title: str, description: str, resolution: str) -> bool:
    """
    Knowledge Base Growth Mechanism (Milestone 4):
    Adds a confirmed resolved bug report along with its verified fix into the FAISS vector store
    so future bug submissions retrieve it during RAG retrieval and duplicate detection.
    """
    try:
        from langchain_core.documents import Document
        content_text = f"Title: {title}\nDescription: {description}\nConfirmed Fix: {resolution}"
        metadata = {
            "bug_id": submission_id,
            "title": title,
            "resolution": resolution,
            "source": "user_resolved_kb"
        }
        doc = Document(page_content=content_text, metadata=metadata)
        create_or_update_faiss_index([doc])
        print(f"[KB Growth] Successfully indexed resolved bug {submission_id} into FAISS vector store.", flush=True)
        return True
    except Exception as e:
        print(f"[KB Growth Warning] Failed to index resolved bug into FAISS: {e}", flush=True)
        return False

