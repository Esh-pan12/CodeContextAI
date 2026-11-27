
from backend.processing.pipeline import process_repository


def test_complete_pipeline():

    files = [
        {
            "path": "backend/cart.py",
            "size": 120,
            "content": """
def calculate_total(price, quantity):
    return price * quantity

class ShoppingCart:
    def add_item(self, item):
        print(item)
"""
        },
        {
            "path": "README.md",
            "size": 100,
            "content": """
# CodeContext AI

An AI-powered codebase understanding platform.
"""
        },
        {
            "path": "notes.txt",
            "size": 50,
            "content": "This file should be ignored."
        }
    ]

    results = process_repository(files)

    # Results should not be empty.
    assert len(results) > 0

    # Every result should contain content, metadata and embedding.
    for result in results:
        assert "content" in result
        assert "metadata" in result
        assert "embedding" in result

        # Verify embedding dimensions.
        assert len(result["embedding"]) == 384

        # Verify metadata.
        assert result["metadata"]["file_path"]
        assert result["metadata"]["language"]

        # Verify code content.
        assert isinstance(result["content"], str)
        assert result["content"].strip()

    # Verify Python file was processed.
    python_chunks = [
        result for result in results
        if result["metadata"]["file_path"] == "backend/cart.py"
    ]

    assert len(python_chunks) > 0

    # Verify Markdown fallback was processed.
    markdown_chunks = [
        result for result in results
        if result["metadata"]["file_path"] == "README.md"
    ]

    assert len(markdown_chunks) > 0
    assert markdown_chunks[0]["metadata"]["element_type"] == "file"

    # Verify unsupported TXT file was ignored.
    assert not any(
        result["metadata"]["file_path"] == "notes.txt"
        for result in results
    )

    print("Python file processing passed!")
    print("Markdown fallback processing passed!")
    print("Unsupported file filtering passed!")
    print("Embedding dimensions verified!")

    print(f"\nTotal processed chunks: {len(results)}")

    print("\nAll pipeline tests passed!")


if __name__ == "__main__":
    test_complete_pipeline()
