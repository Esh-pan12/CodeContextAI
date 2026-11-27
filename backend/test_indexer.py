
from backend.processing.indexer import index_repository
from backend.vector_store.chroma_store import (
    delete_repository,
    get_collection,
    search_chunks,
)


def test_end_to_end_indexing():
    repository_id = "end-to-end-test-repo"

    # Clean up any previous test data.
    delete_repository(repository_id)

    # Simulate files fetched from a GitHub repository.
    python_content = '''
def calculate_order_total(price, quantity):
    return price * quantity


def apply_discount(total, discount):
    return total - (total * discount / 100)
'''

    files = [
        {
            "path": "src/orders.py",
            "size": len(python_content.encode("utf-8")),
            "content": python_content
        }
    ]

    # Step 1: Run the complete indexing workflow.
    result = index_repository(
        files=files,
        repository_id=repository_id
    )

    print("\nIndexing result:", result)

    assert result["status"] == "success"
    assert result["files_received"] == 1
    assert result["chunks_processed"] > 0
    assert result["chunks_stored"] == result["chunks_processed"]

    print("End-to-end indexing passed!")

    # Step 2: Verify that chunks exist in ChromaDB.
    collection = get_collection()

    stored = collection.get(
        where={"repository_id": repository_id},
        include=["documents", "metadatas"]
    )

    assert len(stored["ids"]) > 0

    print("ChromaDB storage verification passed!")

    # Step 3: Perform a natural-language semantic search.
    results = search_chunks(
        query="Where is the order total calculated?",
        n_results=5,
        repository_id=repository_id
    )

    assert len(results) > 0

    assert any(
        "calculate_order_total" in result["content"]
        for result in results
    )

    print("End-to-end semantic search passed!")

    # Step 4: Clean up test data.
    delete_repository(repository_id)

    print("Test cleanup passed!")
    print("\nAll end-to-end indexing tests passed!")


if __name__ == "__main__":
    test_end_to_end_indexing()
