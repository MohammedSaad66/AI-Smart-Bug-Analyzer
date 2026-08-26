from app.config import EMBEDDING_MODEL_NAME

# Lazy singleton — loaded only on first use, not at server startup.
# This prevents the 30-90s import hang from sentence-transformers + torch
# that was causing the frontend health check to see the backend as Offline.
_embedding_model = None

def get_embedding_model():
    """
    Returns the local HuggingFace embedding model (all-MiniLM-L6-v2).
    Model is cached as a module-level singleton after first load.
    Runs 100% locally on CPU without needing API keys.
    """
    global _embedding_model
    if _embedding_model is None:
        try:
            from langchain_huggingface import HuggingFaceEmbeddings
            _embedding_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
        except ImportError:
            from langchain_community.embeddings import HuggingFaceEmbeddings
            _embedding_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)
    return _embedding_model

# TODO (Milestone 3): Add optional cloud embedding adapters (e.g. OpenAI or Gemini embeddings)
