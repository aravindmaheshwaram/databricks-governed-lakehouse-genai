import pytest
from rag_utils import chunk_markdown, cosine_similarity

DOC = """# Returns Policy

## Return window
Customers may return products within 14 days.

## Damaged and expired goods
Damaged products are credited in full.
"""


def test_one_chunk_per_section():
    chunks = chunk_markdown(DOC, "returns_policy.md")
    assert [c["section"] for c in chunks] == ["Return window", "Damaged and expired goods"]


def test_chunk_id_uses_source_and_slug():
    ids = [c["chunk_id"] for c in chunk_markdown(DOC, "returns_policy.md")]
    assert ids == ["returns_policy.md#return-window",
                   "returns_policy.md#damaged-and-expired-goods"]


def test_content_has_title_section_and_body():
    first = chunk_markdown(DOC, "returns_policy.md")[0]
    assert first["content"].startswith("Returns Policy - Return window:")
    assert "14 days" in first["content"]


def test_cosine_identical_vectors():
    assert cosine_similarity([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) == pytest.approx(1.0)


def test_cosine_orthogonal_vectors():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_cosine_opposite_vectors():
    assert cosine_similarity([1.0, 1.0], [-1.0, -1.0]) == pytest.approx(-1.0)