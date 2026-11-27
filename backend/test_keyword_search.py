from backend.vector_store.chroma_store import keyword_search_chunks


def test_keyword_search():

    results = keyword_search_chunks(
        query="index_repository",
        repository_id=4,
        n_results=5
    )

    print("\nKeyword search results:")

    for result in results:
        print(
            result["metadata"].get("file_path"),
            result["metadata"].get("element_name"),
            result["keyword_score"]
        )

    assert len(results) > 0

    print("\nKeyword search test passed!")


if __name__ == "__main__":
    test_keyword_search()