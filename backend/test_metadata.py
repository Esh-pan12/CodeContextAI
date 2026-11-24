
from backend.processing.metadata import extract_metadata


def test_extract_metadata():
    chunk = {
        "file_path": "backend/cart.py",
        "language": "python",
        "type": "function",
        "name": "calculate_total",
        "start_line": 1,
        "end_line": 3,
        "start_byte": 0,
        "end_byte": 75,
        "chunk_index": 0,
        "content": "def calculate_total(price, quantity):\n    return price * quantity"
    }

    metadata = extract_metadata(chunk)

    assert metadata["file_path"] == "backend/cart.py"
    assert metadata["file_name"] == "cart.py"
    assert metadata["directory"] == "backend"
    assert metadata["file_extension"] == ".py"
    assert metadata["language"] == "python"
    assert metadata["element_type"] == "function"
    assert metadata["element_name"] == "calculate_total"
    assert metadata["start_line"] == 1
    assert metadata["end_line"] == 3
    assert metadata["start_byte"] == 0
    assert metadata["end_byte"] == 75
    assert metadata["chunk_index"] == 0

    # Code content should not be included in metadata.
    assert "content" not in metadata

    print("Metadata extraction test passed!")


def test_file_level_metadata():
    chunk = {
        "file_path": "README.md",
        "language": "markdown",
        "type": "file",
        "name": "README.md",
        "start_line": 1,
        "end_line": 10,
        "start_byte": 0,
        "end_byte": 250,
        "chunk_index": 0
    }

    metadata = extract_metadata(chunk)

    assert metadata["element_type"] == "file"
    assert metadata["element_name"] == "README.md"
    assert metadata["file_extension"] == ".md"

    print("File-level metadata test passed!")


if __name__ == "__main__":
    test_extract_metadata()
    test_file_level_metadata()
    print("All metadata tests passed!")
