
from backend.processing.chunker import (
    count_tokens,
    chunk_file,
    split_oversized_element
)


sample_code = """
def calculate_total(price, quantity):
    return price * quantity

class ShoppingCart:
    def add_item(self, item):
        print(item)
"""


# Test 1: Token counting
token_count = count_tokens(sample_code)

print("Token count:", token_count)
assert token_count > 0


# Test 2: Normal structure-aware chunking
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
            "content": "def calculate_total(price, quantity):\n    return price * quantity"
        }
    ]
}

chunks = chunk_file(parsed_file)

print("\nStructure-aware chunks:")
for chunk in chunks:
    print(chunk["name"], chunk["token_count"])

assert len(chunks) == 1
assert chunks[0]["file_path"] == "src/cart.py"
assert chunks[0]["language"] == "python"


# Test 3: Oversized element splitting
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
    "content": large_content
}

split_chunks = split_oversized_element(
    large_element,
    max_tokens=50,
    overlap=10
)

print("\nOversized element:")
print("Number of chunks:", len(split_chunks))

assert len(split_chunks) > 1
assert all(chunk["is_split"] for chunk in split_chunks)
print("Token counts:", [c["token_count"] for c in split_chunks])
print("Maximum token count:", max(c["token_count"] for c in split_chunks))
print("First chunk content:", repr(split_chunks[0]["content"][:200]))
print("First chunk length:", len(split_chunks[0]["content"]))
assert all(chunk["token_count"] <= 50 for chunk in split_chunks)

# Test 4: Fallback for files without structures
empty_parsed_file = {
    "file_path": "src/example.py",
    "language": "python",
    "elements": []
}

fallback_chunks = chunk_file(
    empty_parsed_file,
    source_content="x = 10\nprint(x)"
)

assert len(fallback_chunks) == 1
assert fallback_chunks[0]["type"] == "file"


print("\nAll chunker tests passed!")


# Test 5: Verify overlap between consecutive chunks
for i in range(len(split_chunks) - 1):
    assert (
        split_chunks[i]["end_byte"]
        > split_chunks[i + 1]["start_byte"]
    ), "Consecutive chunks must overlap"

print("Overlap validation passed!")

# Test 6: Verify source byte offsets
source_bytes = large_content.encode("utf-8")

for chunk in split_chunks:
    extracted_content = source_bytes[
        chunk["start_byte"]:chunk["end_byte"]
    ].decode("utf-8")

    assert extracted_content == chunk["content"]

print("Byte offset validation passed!")

# Test 7: Verify source line numbers
for chunk in split_chunks:
    expected_start_line = (
        10 + source_bytes[:chunk["start_byte"]].decode("utf-8").count("\n")
    )

    expected_end_line = (
        10 + source_bytes[:chunk["end_byte"]].decode("utf-8").count("\n")
    )

    assert chunk["start_line"] == expected_start_line
    assert chunk["end_line"] == expected_end_line

print("Line number validation passed!")