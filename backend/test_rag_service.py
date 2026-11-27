from backend.rag.rag_service import retrieve_context


def test_retrieve_context():
    # Replace this with the actual database ID
    # of your indexed CodeContextAI repository.
    repository_id = 4

    result = retrieve_context(
        query="index_repository",
        repository_id=4,
        n_results=5
    )

    print("\nRetrieved chunks:", result["retrieved_chunks"])
    print("\nGenerated context:\n")
    print(result["context"])

    print("\nSources:")
    for source in result["sources"]:
        print(source)

    assert result["query"]
    assert result["repository_id"] == str(repository_id)
    assert isinstance(result["context"], str)
    assert isinstance(result["sources"], list)

    print("\nRAG retrieval test passed!")


if __name__ == "__main__":
    test_retrieve_context()