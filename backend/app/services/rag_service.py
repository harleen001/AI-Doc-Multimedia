"""RAG (Retrieval-Augmented Generation) service for Q&A."""
import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.services.vector_store import search_faiss
from app.core.config import settings

logger = logging.getLogger(__name__)


def build_context_from_chunks(chunks: List[Dict[str, Any]]) -> str:
    """Build a context string from retrieved chunks, including timestamps."""
    parts = []
    for chunk in chunks:
        meta = chunk.get("metadata", {})
        source = meta.get("file_name", "Unknown source")
        timestamp_start = meta.get("timestamp_start")
        timestamp_end = meta.get("timestamp_end")

        if timestamp_start is not None:
            ts = f" [Timestamp: {timestamp_start:.1f}s - {timestamp_end:.1f}s]"
        else:
            page = meta.get("page_number")
            ts = f" [Page {page}]" if page else ""

        parts.append(f"Source: {source}{ts}\n{chunk['text']}")

    return "\n\n---\n\n".join(parts)


def get_best_timestamp_from_chunks(chunks: List[Dict[str, Any]]) -> Optional[Dict]:
    """Get the best matching timestamp chunk from the retrieved results."""
    for chunk in chunks:
        meta = chunk.get("metadata", {})
        if meta.get("timestamp_start") is not None:
            return {
                "file_id": meta.get("file_id"),
                "file_name": meta.get("file_name"),
                "timestamp_start": meta.get("timestamp_start"),
                "timestamp_end": meta.get("timestamp_end"),
            }
    return None


def answer_question(
    question: str,
    file_ids: List[str],
    chat_history: List[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Answer a question using RAG over the provided files.
    Returns dict with 'answer', 'source_file_id', 'source_file_name', 'timestamp', 'timestamp_end'.
    """
    chat_history = chat_history or []

    relevant_chunks = search_faiss(file_ids, question, top_k=5)
    context = build_context_from_chunks(relevant_chunks)
    timestamp_info = get_best_timestamp_from_chunks(relevant_chunks)

    if settings.GROQ_API_KEY:
        answer = _answer_with_groq(question, context, chat_history)
    elif settings.OPENAI_API_KEY:
        answer = _answer_with_openai(question, context, chat_history)
    else:
        answer = _answer_with_fallback(question, context, relevant_chunks)

    result = {
        "answer": answer,
        "source_file_id": None,
        "source_file_name": None,
        "timestamp": None,
        "timestamp_end": None,
    }

    if timestamp_info:
        result.update({
            "source_file_id": timestamp_info["file_id"],
            "source_file_name": timestamp_info["file_name"],
            "timestamp": timestamp_info["timestamp_start"],
            "timestamp_end": timestamp_info["timestamp_end"],
        })
    elif relevant_chunks:
        meta = relevant_chunks[0].get("metadata", {})
        result.update({
            "source_file_id": meta.get("file_id"),
            "source_file_name": meta.get("file_name"),
        })

    return result


def _answer_with_groq(question: str, context: str, chat_history: List[Dict]) -> str:
    """Use Groq LLM to answer based on context (fast inference)."""
    from groq import Groq

    client = Groq(api_key=settings.GROQ_API_KEY)

    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert AI assistant that answers questions based on provided document context. "
                "Always base your answers on the provided context. "
                "If the answer references a specific timestamp from a video or audio, "
                "mention it clearly in your response."
            ),
        }
    ]

    for msg in chat_history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({
        "role": "user",
        "content": f"Context:\n{context}\n\nQuestion: {question}",
    })

    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=messages,
        temperature=0.1,
        max_tokens=1500,
    )

    return response.choices[0].message.content


def _answer_with_openai(question: str, context: str, chat_history: List[Dict]) -> str:
    """Use OpenAI GPT to answer based on context."""
    from openai import OpenAI

    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert AI assistant that answers questions based on provided document context. "
                "Always base your answers on the provided context. "
                "If the answer references a specific timestamp from a video or audio, "
                "mention it clearly in your response."
            ),
        }
    ]

    for msg in chat_history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({
        "role": "user",
        "content": f"Context:\n{context}\n\nQuestion: {question}",
    })

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.1,
        max_tokens=1500,
    )

    return response.choices[0].message.content


def _answer_with_fallback(question: str, context: str, chunks: List[Dict]) -> str:
    """Fallback answer when OpenAI is not configured."""
    if not chunks:
        return "I couldn't find relevant information in the uploaded documents to answer your question."

    best_chunk = chunks[0]
    meta = best_chunk.get("metadata", {})
    source = meta.get("file_name", "uploaded file")
    timestamp = meta.get("timestamp_start")

    if timestamp is not None:
        ts_str = f" (at {timestamp:.1f}s)"
    else:
        page = meta.get("page_number")
        ts_str = f" (page {page})" if page else ""

    text = best_chunk["text"][:500]
    return (
        f"Based on the content from '{source}'{ts_str}:\n\n{text}\n\n"
        f"(Note: Configure OPENAI_API_KEY for more intelligent answers.)"
    )


def summarize_file(file_ids: List[str], file_name: str) -> str:
    """Generate a summary of the file content."""
    chunks = search_faiss(file_ids, "main topics and key points summary overview", top_k=8)

    if not chunks:
        return "No content available to summarize."

    context = build_context_from_chunks(chunks[:5])

    summary_messages = [
        {"role": "system", "content": "You are an expert summarizer. Create a concise but comprehensive summary."},
        {"role": "user", "content": f"Summarize the following content from '{file_name}':\n\n{context}"},
    ]

    if settings.GROQ_API_KEY:
        from groq import Groq
        client = Groq(api_key=settings.GROQ_API_KEY)
        response = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=summary_messages,
            temperature=0.3,
            max_tokens=800,
        )
        return response.choices[0].message.content
    elif settings.OPENAI_API_KEY:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=summary_messages,
            temperature=0.3,
            max_tokens=800,
        )
        return response.choices[0].message.content
    else:
        text = "\n".join([c["text"][:200] for c in chunks[:3]])
        return f"Summary of '{file_name}':\n\n{text[:800]}\n\n(Add a GROQ_API_KEY or OPENAI_API_KEY for AI-powered summaries.)"
