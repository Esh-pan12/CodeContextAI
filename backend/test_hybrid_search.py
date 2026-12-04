
from backend.rag.rag_service import hybrid_search_chunks


def test_hybrid_search():

    results = hybrid_search_chunks(
        query="index_repository",
        repository_id=4,
        n_results=5
    )

    print("\nHybrid search results:\n")

    for rank, result in enumerate(results, start=1):
        print(f"Rank: {rank}")
        print("File:", result["metadata"].get("file_path"))
        print("Element:", result["metadata"].get("element_name"))
        print("RRF score:", result["rrf_score"])
        print("-" * 40)

    assert len(results) > 0

    assert any(
        result["metadata"].get("element_name") == "index_repository"
        for result in results
    )

    print("\nHybrid search test passed!")


if __name__ == "__main__":
    test_hybrid_search()
