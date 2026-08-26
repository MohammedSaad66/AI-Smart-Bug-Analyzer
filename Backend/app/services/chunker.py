from typing import List, Dict, Any
from app.config import CHUNK_SIZE, CHUNK_OVERLAP

def chunk_bug_text(
    cleaned_text: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP
) -> List[Dict[str, Any]]:
    """
    Splits long bug report text into manageable text chunks using RecursiveCharacterTextSplitter.
    
    Args:
        cleaned_text (str): Preprocessed bug report text.
        chunk_size (int): Max characters per chunk (default from config).
        chunk_overlap (int): Overlap characters between adjacent chunks.
        
    Returns:
        List[Dict[str, Any]]: List of chunk objects containing index, content, and char_length.
    """
    if not cleaned_text:
        return []
        
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    # Initialize recursive text splitter with sensible separator hierarchy (\n\n, \n, space)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""]
    )
    
    raw_chunks = splitter.split_text(cleaned_text)
    
    chunks_info = []
    for idx, chunk in enumerate(raw_chunks):
        chunks_info.append({
            "chunk_index": idx + 1,
            "content": chunk,
            "char_length": len(chunk)
        })
        
    return chunks_info

# TODO (Milestone 2): Implement AST-aware code chunking or stack trace frame boundary chunking if needed.
