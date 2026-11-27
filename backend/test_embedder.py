
import math

from backend.processing.embedder import (
    EMBEDDING_DIMENSION,
    generate_embedding,
    generate_embeddings,
)


def test_single_embedding():
    code = """
def calculate_total(price, quantity):
    return price * quantity
"""

    embedding = generate_embedding(code)

    assert isinstance(embedding, list)
    assert len(embedding) == EMBEDDING_DIMENSION
    assert all(isinstance(value, float) for value in embedding)
    assert all(math.isfinite(value) for value in embedding)

    # Normalized embeddings should have a magnitude close to 1.
    magnitude = math.sqrt(sum(value ** 2 for value in embedding))
    assert math.isclose(magnitude, 1.0, rel_tol=1e-5)

    print("Single embedding test passed!")


def test_batch_embeddings():
    code_chunks = [
        "def add(a, b): return a + b",
        "def subtract(a, b): return a - b",
        "class ShoppingCart: pass",
    ]

    embeddings = generate_embeddings(code_chunks)

    assert len(embeddings) == len(code_chunks)

    for embedding in embeddings:
        assert len(embedding) == EMBEDDING_DIMENSION
        assert all(math.isfinite(value) for value in embedding)

    print("Batch embedding test passed!")


def test_empty_batch():
    embeddings = generate_embeddings([])

    assert embeddings == []

    print("Empty batch test passed!")


def test_invalid_input():
    invalid_inputs = ["", "   ", None]

    for invalid_input in invalid_inputs:
        try:
            generate_embedding(invalid_input)
            assert False, "Expected ValueError"
        except ValueError:
            pass

    print("Invalid input test passed!")


if __name__ == "__main__":
    test_single_embedding()
    test_batch_embeddings()
    test_empty_batch()
    test_invalid_input()

    print("\nAll embedding tests passed!")
