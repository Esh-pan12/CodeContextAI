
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


def test_overlapping_chunks_remove_duplicate_context():
    chunks = [
        {
            "id": "chunk-1",
            "content": "def calculate():\n    total = 10\n    return total",
            "metadata": {
                "file_path": "backend/math.py",
                "start_line": 1,
                "end_line": 3,
                "start_byte": 0,
                "end_byte": 48,
                "element_type": "function",
                "element_name": "calculate"
            },
            "distance": 0.1
        },
        {
            "id": "chunk-2",
            "content": "    return total\n    print('done')",
            "metadata": {
                "file_path": "backend/math.py",
                "start_line": 3,
                "end_line": 4,
                "start_byte": 32,
                "end_byte": 66,
                "element_type": "function",
                "element_name": "calculate"
            },
            "distance": 0.2
        }
    ]

    result = build_context(chunks)

    # Original source content must remain unchanged.
    assert result["sources"][0]["content"] == chunks[0]["content"]
    assert result["sources"][1]["content"] == chunks[1]["content"]

    # Both original chunks must remain available for citations.
    assert len(result["sources"]) == 2
    assert result["sources"][0]["chunk_id"] == "chunk-1"
    assert result["sources"][1]["chunk_id"] == "chunk-2"
    # The overlapping line should appear only once in LLM context.
    assert result["context"].count("return total") == 1
    # Both original source references must remain intact.
    assert len(result["sources"]) == 2


def test_non_overlapping_chunks_are_preserved():
    chunks = [
        {
            "id": "chunk-1",
            "content": "def first():\n    pass",
            "metadata": {
                "file_path": "backend/example.py",
                "start_line": 1,
                "end_line": 2,
                "start_byte": 0,
                "end_byte": 21,
                "element_type": "function",
                "element_name": "first"
            }
        },
        {
            "id": "chunk-2",
            "content": "def second():\n    pass",
            "metadata": {
                "file_path": "backend/example.py",
                "start_line": 5,
                "end_line": 6,
                "start_byte": 50,
                "end_byte": 73,
                "element_type": "function",
                "element_name": "second"
            }
        }
    ]

    result = build_context(chunks)

    assert "def first():" in result["context"]
    assert "def second():" in result["context"]
    assert len(result["sources"]) == 2


def test_overlapping_chunks_from_different_files_are_preserved():
    chunks = [
        {
            "id": "chunk-1",
            "content": "def calculate():\n    return 10",
            "metadata": {
                "file_path": "backend/a.py",
                "start_byte": 0,
                "end_byte": 31,
                "start_line": 1,
                "end_line": 2,
                "element_type": "function",
                "element_name": "calculate"
            }
        },
        {
            "id": "chunk-2",
            "content": "def calculate():\n    return 20",
            "metadata": {
                "file_path": "backend/b.py",
                "start_byte": 0,
                "end_byte": 31,
                "start_line": 1,
                "end_line": 2,
                "element_type": "function",
                "element_name": "calculate"
            }
        }
    ]

    result = build_context(chunks)

    assert "return 10" in result["context"]
    assert "return 20" in result["context"]
    assert len(result["sources"]) == 2
    # Both source references must still retain their original content.
    assert len(result["sources"]) == 2
def test_mismatched_byte_offsets_preserve_content():
    chunks = [
        {
            "id": "chunk-1",
            "content": "def first():\n    return 10",
            "metadata": {
                "file_path": "example.py",
                "start_byte": 0,
                "end_byte": 100,  # Intentionally incorrect
                "start_line": 1,
                "end_line": 2,
                "element_type": "function",
                "element_name": "first"
            }
        },
        {
            "id": "chunk-2",
            "content": "def second():\n    return 20",
            "metadata": {
                "file_path": "example.py",
                "start_byte": 10,
                "end_byte": 38,
                "start_line": 3,
                "end_line": 4,
                "element_type": "function",
                "element_name": "second"
            }
        }
    ]

    result = build_context(chunks)

    assert "def first():" in result["context"]
    assert "def second():" in result["context"]
    assert "return 10" in result["context"]
    assert "return 20" in result["context"]
    assert len(result["sources"]) == 2

if __name__ == "__main__":
    test_context_construction()
    test_source_metadata()
    test_empty_chunks()
    test_context_size_limit()
    test_invalid_inputs()

    print("\nAll context builder tests passed!")
