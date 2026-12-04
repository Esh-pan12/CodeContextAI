
from backend.rag.citation_validator import validate_source_citations


def test_valid_citations():
    answer = "Indexing happens in indexer.py [SOURCE 1]."
    sources = [
        {"source_id": 1},
        {"source_id": 2},
    ]

    result = validate_source_citations(answer, sources)

    assert result["is_valid"] is True
    assert result["valid_citations"] == [1]
    assert result["invalid_citations"] == []
    assert result["has_citations"] is True


def test_invalid_citations():
    answer = "Data is stored in ChromaDB [SOURCE 5]."
    sources = [
        {"source_id": 1},
        {"source_id": 2},
    ]

    result = validate_source_citations(answer, sources)

    assert result["is_valid"] is False
    assert result["invalid_citations"] == [5]


def test_missing_citations():
    answer = "Repository indexing processes source files."
    sources = [
        {"source_id": 1},
        {"source_id": 2},
    ]

    result = validate_source_citations(answer, sources)

    assert result["is_valid"] is False
    assert result["has_citations"] is False
    assert result["valid_citations"] == []


def test_duplicate_citations():
    answer = (
        "Indexing happens in indexer.py [SOURCE 1]. "
        "Storage happens in ChromaDB [SOURCE 1]."
    )
    sources = [
        {"source_id": 1},
    ]

    result = validate_source_citations(answer, sources)

    assert result["is_valid"] is True
    assert result["valid_citations"] == [1]


if __name__ == "__main__":
    test_valid_citations()
    test_invalid_citations()
    test_missing_citations()
    test_duplicate_citations()

    print("All citation validator tests passed!")
