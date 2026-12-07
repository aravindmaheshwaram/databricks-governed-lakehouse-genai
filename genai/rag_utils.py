"""
Helpers for the policy RAG assistant.
Covered by tests/test_rag_utils.py.
"""
import math
import re


def chunk_markdown(text, source):
    """Split a markdown policy into one chunk per '## ' section."""
    title_match = re.search(r"^# (.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else source

    chunks = []
    for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        heading, _, body = part.partition("\n")
        heading = heading.strip()
        body = " ".join(body.split())
        if body:
            chunks.append({
                "chunk_id": f"{source}#{heading.lower().replace(' ', '-')}",
                "source": source,
                "title": title,
                "section": heading,
                "content": f"{title} - {heading}: {body}",
            })
    return chunks


def cosine_similarity(a, b):
    """Cosine similarity of two vectors; 0.0 if either is all zeros."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


def top_k(query_vector, chunks, k=3):
    """Return the k chunks most similar to query_vector, with scores."""
    scored = [(cosine_similarity(query_vector, c["embedding"]), c) for c in chunks]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [{**c, "score": round(s, 4)} for s, c in scored[:k]]