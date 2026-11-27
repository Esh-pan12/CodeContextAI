
from backend.vector_store.chroma_store import (
    get_chroma_client,
    get_collection,
    COLLECTION_NAME,
    add_chunks,
    delete_repository,
    search_chunks,
    replace_repository_chunks,
)
from backend.processing.embedder import generate_embeddings


def test_chroma_initialization():
    client = get_chroma_client()

    assert client is not None

    print("ChromaDB client initialized!")


def test_collection_creation():
    collection = get_collection()

    assert collection.name == COLLECTION_NAME
    assert collection.count() == 0

    print("ChromaDB collection created!")
    print("Collection name:", collection.name)
    print("Initial record count:", collection.count())


if __name__ == "__main__":
    test_chroma_initialization()
    test_collection_creation()

    print("All ChromaDB initialization tests passed!")


def test_chunk_insertion():
    repository_id = "test-repo-101"

    chunks = [
        {
            "content": "def add(a, b): return a + b",
            "metadata": {
                "file_path": "backend/math.py",
                "file_name": "math.py",
                "language": "python",
                "element_type": "function",
                "element_name": "add",
                "start_line": 1,
                "end_line": 1,
                "start_byte": 0,
                "end_byte": 27,
                "chunk_index": 0,
            },
            "embedding": [0.01] * 384
        }
    ]

    # Insert the chunk.
    inserted = add_chunks(chunks, repository_id)

    assert inserted == 1

    collection = get_collection()

    first_count = collection.count()

    # Insert the same chunk again.
    inserted_again = add_chunks(chunks, repository_id)

    second_count = collection.count()

    assert inserted_again == 1
    assert first_count == second_count

    print("Chunk insertion passed!")
    print("Duplicate handling passed!")

    # Clean up test records.
    delete_repository(repository_id)

    assert collection.count() == 0

    print("Repository deletion passed!")


def test_semantic_search():
    repo_a = "search-test-repo-A"
    repo_b = "search-test-repo-B"

    # Clean up any previous test records.
    delete_repository(repo_a)
    delete_repository(repo_b)

    code_chunks = [
        {
            "content": "def calculate_total(price, quantity): return price * quantity",
            "metadata": {
                "file_path": "cart.py",
                "language": "python",
                "type": "function",
                "name": "calculate_total",
                "start_line": 1,
                "end_line": 1,
                "start_byte": 0,
                "end_byte": 62,
                "chunk_index": 0
            }
        },
        {
            "content": "def send_email(recipient, message): pass",
            "metadata": {
                "file_path": "email.py",
                "language": "python",
                "type": "function",
                "name": "send_email",
                "start_line": 1,
                "end_line": 1,
                "start_byte": 0,
                "end_byte": 41,
                "chunk_index": 0
            }
        }
    ]

    other_repo_chunk = {
        "content": "def calculate_discount(price, percentage): return price * percentage / 100",
        "metadata": {
            "file_path": "discount.py",
            "language": "python",
            "type": "function",
            "name": "calculate_discount",
            "start_line": 1,
            "end_line": 1,
            "start_byte": 0,
            "end_byte": 75,
            "chunk_index": 0
        }
    }

    # Generate real embeddings.
    contents = [chunk["content"] for chunk in code_chunks]
    embeddings = generate_embeddings(contents)

    for chunk, embedding in zip(code_chunks, embeddings):
        chunk["embedding"] = embedding

    other_repo_chunk["embedding"] = generate_embeddings(
        [other_repo_chunk["content"]]
    )[0]

    # Store chunks in two separate repositories.
    assert add_chunks(code_chunks, repo_a) == 2
    assert add_chunks([other_repo_chunk], repo_b) == 1

    # Search within repository A.
    results = search_chunks(
        query="Where is the total price calculated?",
        n_results=5,
        repository_id=repo_a
    )

    assert len(results) > 0

    for result in results:
        assert result["content"]
        assert result["metadata"]["repository_id"] == repo_a
        assert "distance" in result

    print("Semantic search passed!")
    print("Repository filtering passed!")
    print("Retrieved chunks:", len(results))

    # Verify global search can access both repositories.
    all_results = search_chunks(
        query="calculate price",
        n_results=5
    )

    repository_ids = {
        result["metadata"]["repository_id"]
        for result in all_results
    }

    assert repo_a in repository_ids
    assert repo_b in repository_ids

    print("Cross-repository search passed!")

    # Clean up test data.
    delete_repository(repo_a)
    delete_repository(repo_b)

    print("Search test cleanup passed!")

def test_repository_reindexing():
    repo_id = "reindex-test-repo"

    # Start with a clean test repository.
    delete_repository(repo_id)

    initial_contents = [
        "def calculate_total(): return 100",
        "def send_email(): print('Sending email')",
        "def calculate_discount(): return 10"
    ]

    initial_embeddings = generate_embeddings(initial_contents)

    initial_chunks = [
        {
            "content": content,
            "metadata": {
                "file_path": f"src/file_{i}.py",
                "chunk_index": 0,
                "language": "python",
                "element_type": "function",
                "element_name": f"function_{i}",
                "start_line": 1,
                "end_line": 2
            },
            "embedding": embedding
        }
        for i, (content, embedding)
        in enumerate(zip(initial_contents, initial_embeddings))
    ]

    # First indexing: 3 chunks.
    replace_repository_chunks(initial_chunks, repo_id)

    collection = get_collection()

    assert collection.count() >= 3

    # Re-index with only 2 chunks.
    updated_contents = [
        "def calculate_total(): return 200",
        "def send_email(): print('Email sent')"
    ]

    updated_embeddings = generate_embeddings(updated_contents)

    updated_chunks = [
        {
            "content": content,
            "metadata": {
                "file_path": f"src/file_{i}.py",
                "chunk_index": 0,
                "language": "python",
                "element_type": "function",
                "element_name": f"function_{i}",
                "start_line": 1,
                "end_line": 2
            },
            "embedding": embedding
        }
        for i, (content, embedding)
        in enumerate(zip(updated_contents, updated_embeddings))
    ]

    replace_repository_chunks(updated_chunks, repo_id)

    # Verify only the 2 updated chunks remain.
    stored = collection.get(
        where={"repository_id": repo_id},
        include=["documents"]
    )

    assert len(stored["ids"]) == 2
    assert set(stored["documents"]) == set(updated_contents)

    print("Repository re-indexing passed!")
    print("Stale chunk removal passed!")

    # Cleanup.
    delete_repository(repo_id)

if __name__ == "__main__":
    test_chroma_initialization()
    test_collection_creation()
    test_chunk_insertion()
    test_semantic_search()
    test_repository_reindexing()

    print("All ChromaDB tests passed!")