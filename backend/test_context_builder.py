
from backend.rag.context_builder import build_context


def test_context_construction():
    chunks = [
        {
            "id": "chunk-1",
            "content": "def calculate_total():\n    return 100",
            "metadata": {
                "file_path": "backend/orders.py",
                "start_line": 10,
                "end_line": 11,
                "element_type": "function",
                "element_name": "calculate_total"
            },
            "distance": 0.12
        },
        {
            "id": "chunk-2",
            "content": "def process_order():\n    pass",
            "metadata": {
                "file_path": "backend/order_service.py",
                "start_line": 20,
                "end_line": 21,
                "element_type": "function",
                "element_name": "process_order"
            },
            "distance": 0.18
        }
    ]

    result = build_context(chunks)

    assert len(result["sources"]) == 2
    assert "backend/orders.py" in result["context"]
    assert "calculate_total" in result["context"]
    assert "backend/order_service.py" in result["context"]

    print("Context construction test passed!")


def test_source_metadata():
    chunks = [
        {
            "id": "chunk-1",
            "content": "class Repository:\n    pass",
            "metadata": {
                "file_path": "backend/models.py",
                "start_line": 5,
                "end_line": 6,
                "element_type": "class",
                "element_name": "Repository"
            },
            "distance": 0.15
        }
    ]

    result = build_context(chunks)

    source = result["sources"][0]

    assert source["file_path"] == "backend/models.py"
    assert source["start_line"] == 5
    assert source["end_line"] == 6
    assert source["chunk_id"] == "chunk-1"

    print("Source metadata test passed!")


def test_empty_chunks():
    result = build_context([])

    assert result["context"] == ""
    assert result["sources"] == []

    print("Empty chunks test passed!")


def test_context_size_limit():
    chunks = [
        {
            "id": "chunk-1",
            "content": "x" * 1000,
            "metadata": {
                "file_path": "large.py",
                "start_line": 1,
                "end_line": 100,
                "element_type": "function",
                "element_name": "large_function"
            },
            "distance": 0.1
        }
    ]

    result = build_context(
        chunks,
        max_context_chars=100
    )

    assert result["context"] == ""
    assert result["sources"] == []

    print("Context size limit test passed!")


def test_invalid_inputs():
    try:
        build_context("invalid")
        assert False, "Expected ValueError"
    except ValueError:
        pass

    try:
        build_context([], max_context_chars=0)
        assert False, "Expected ValueError"
    except ValueError:
        pass

    print("Input validation test passed!")


if __name__ == "__main__":
    test_context_construction()
    test_source_metadata()
    test_empty_chunks()
    test_context_size_limit()
    test_invalid_inputs()

    print("\nAll context builder tests passed!")
