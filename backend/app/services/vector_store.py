"""Vector store service using FAISS for document chunk storage and retrieval."""
import os
import json
import pickle
import logging
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


def get_embedding_model():
    """Get OpenAI embeddings or fallback to simple TF-IDF style."""
    if settings.OPENAI_API_KEY:
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(api_key=settings.OPENAI_API_KEY)
    else:
        from langchain_community.embeddings import FakeEmbeddings
        return FakeEmbeddings(size=1536)


def split_text_into_chunks(text: str, metadata: Optional[Dict] = None) -> List[Dict[str, Any]]:
    """Split text into chunks with metadata."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    meta = metadata or {}
    return [{"text": chunk, "metadata": meta} for chunk in chunks]


def split_segments_into_chunks(segments: List[Dict], file_id: str, file_name: str) -> List[Dict[str, Any]]:
    """Split transcription segments into chunks, preserving timestamps."""
    chunks = []
    current_text = ""
    current_start = None
    current_end = None

    for seg in segments:
        if current_start is None:
            current_start = seg["start"]

        if len(current_text) + len(seg["text"]) > settings.CHUNK_SIZE and current_text:
            chunks.append({
                "text": current_text.strip(),
                "metadata": {
                    "file_id": file_id,
                    "file_name": file_name,
                    "timestamp_start": current_start,
                    "timestamp_end": current_end,
                    "source": "transcription",
                },
            })
            current_text = seg["text"]
            current_start = seg["start"]
            current_end = seg["end"]
        else:
            current_text += " " + seg["text"]
            current_end = seg["end"]

    if current_text.strip():
        chunks.append({
            "text": current_text.strip(),
            "metadata": {
                "file_id": file_id,
                "file_name": file_name,
                "timestamp_start": current_start,
                "timestamp_end": current_end,
                "source": "transcription",
            },
        })

    return chunks


def get_index_path(file_id: str) -> str:
    os.makedirs(settings.FAISS_INDEX_DIR, exist_ok=True)
    return os.path.join(settings.FAISS_INDEX_DIR, file_id)


def store_chunks_in_faiss(file_id: str, chunks: List[Dict[str, Any]]) -> bool:
    """Store text chunks in a FAISS index for the given file."""
    try:
        import faiss
        embedder = get_embedding_model()

        texts = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]

        embeddings = embedder.embed_documents(texts)
        embeddings_array = np.array(embeddings, dtype=np.float32)

        dimension = embeddings_array.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(embeddings_array)

        index_path = get_index_path(file_id)
        faiss.write_index(index, f"{index_path}.faiss")

        with open(f"{index_path}_metadata.json", "w") as f:
            json.dump({"texts": texts, "metadatas": metadatas}, f)

        logger.info(f"Stored {len(chunks)} chunks for file {file_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to store chunks in FAISS for file {file_id}: {e}")
        raise


def search_faiss(file_ids: List[str], query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Search FAISS indexes for relevant chunks matching the query."""
    try:
        import faiss
        embedder = get_embedding_model()

        query_embedding = np.array([embedder.embed_query(query)], dtype=np.float32)
        results = []

        for file_id in file_ids:
            index_path = get_index_path(file_id)
            faiss_file = f"{index_path}.faiss"
            meta_file = f"{index_path}_metadata.json"

            if not os.path.exists(faiss_file):
                continue

            index = faiss.read_index(faiss_file)
            with open(meta_file) as f:
                data = json.load(f)

            texts = data["texts"]
            metadatas = data["metadatas"]

            k = min(top_k, index.ntotal)
            if k == 0:
                continue

            distances, indices = index.search(query_embedding, k)

            for dist, idx in zip(distances[0], indices[0]):
                if idx >= 0:
                    results.append({
                        "text": texts[idx],
                        "metadata": metadatas[idx],
                        "score": float(dist),
                    })

        results.sort(key=lambda x: x["score"])
        return results[:top_k]
    except Exception as e:
        logger.error(f"FAISS search failed: {e}")
        return []


def delete_file_index(file_id: str):
    """Remove a file's FAISS index."""
    index_path = get_index_path(file_id)
    for ext in [".faiss", "_metadata.json"]:
        path = f"{index_path}{ext}"
        if os.path.exists(path):
            os.unlink(path)
