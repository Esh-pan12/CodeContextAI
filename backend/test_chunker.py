
from backend.processing.chunker import (
    count_tokens,
    chunk_file,
    split_oversized_element,
)


sample_code = """
def calculate_total(price, quantity):
    return price * quantity

class ShoppingCart:
    def add_item(self, item):
        print(item)
"""


def create_split_chunks():
    """Create oversized chunks for reuse across tests."""

    large_content = "\n".join(
        f"    result_{i} = calculate({i})"
        for i in range(100)
    )

    large_element = {
        "type": "function",
        "name": "large_function",
        "start_line": 10,
        "end_line": 109,
        "start_byte": 0,
        "end_byte": len(large_content.encode("utf-8")),
        "content": large_content,
    }

    split_chunks = split_oversized_element(
        large_element,
        max_tokens=50,
        overlap=10,
    )

    return large_content, split_chunks


def test_token_counting():
    token_count = count_tokens(sample_code)

    assert token_count > 0


def test_structure_aware_chunking():
    parsed_file = {
        "file_path": "src/cart.py",
        "language": "python",
        "elements": [
            {
                "type": "function",
                "name": "calculate_total",
                "start_line": 2,
                "end_line": 3,
                "start_byte": 1,
                "end_byte": 66,
                "content": (
                    "def calculate_total(price, quantity):\n"
                    "    return price * quantity"
                ),
            }
        ],
    }

    chunks = chunk_file(parsed_file)

    assert len(chunks) == 1
    assert chunks[0]["file_path"] == "src/cart.py"
    assert chunks[0]["language"] == "python"


def test_oversized_element_splitting():
    _, split_chunks = create_split_chunks()

    assert len(split_chunks) > 1
    assert all(chunk["is_split"] for chunk in split_chunks)
    assert all(chunk["token_count"] <= 50 for chunk in split_chunks)


def test_fallback_chunking():
    empty_parsed_file = {
        "file_path": "src/example.py",
        "language": "python",
        "elements": [],
    }

    fallback_chunks = chunk_file(
        empty_parsed_file,
        source_content="x = 10\nprint(x)",
    )

    assert len(fallback_chunks) == 1
    assert fallback_chunks[0]["type"] == "file"


def test_chunk_overlap():
    _, split_chunks = create_split_chunks()

    assert len(split_chunks) > 1

    for i in range(len(split_chunks) - 1):
        assert (
            split_chunks[i]["end_byte"]
            > split_chunks[i + 1]["start_byte"]
        ), "Consecutive chunks must overlap"


def test_source_byte_offsets():
    large_content, split_chunks = create_split_chunks()
    source_bytes = large_content.encode("utf-8")

    for chunk in split_chunks:
        extracted_content = source_bytes[
            chunk["start_byte"]:chunk["end_byte"]
        ].decode("utf-8")

        assert extracted_content == chunk["content"]


def test_source_line_numbers():
    large_content, split_chunks = create_split_chunks()
    source_bytes = large_content.encode("utf-8")

    for chunk in split_chunks:
        expected_start_line = (
            10
            + source_bytes[:chunk["start_byte"]]
            .decode("utf-8")
            .count("\n")
        )

        expected_end_line = (
            10
            + source_bytes[:chunk["end_byte"]]
            .decode("utf-8")
            .count("\n")
        )

        assert chunk["start_line"] == expected_start_line
        assert chunk["end_line"] == expected_end_line
