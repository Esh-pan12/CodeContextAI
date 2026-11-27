from backend.vector_store.chroma_store import search_chunks
from backend.rag.context_builder import build_context


def retrieve_context(
    query: str,
    repository_id: str | int,
    n_results: int = 5,
    max_context_chars: int = 12000
) -> dict:
    """
    Retrieve relevant code chunks and construct context
    for answering a user's codebase question.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    if n_results <= 0:
        raise ValueError("n_results must be positive")

    if repository_id is None:
        raise ValueError("Repository ID is required")

    # Step 1: Retrieve semantically similar chunks
    chunks = search_chunks(
        query=query,
        n_results=n_results,
        repository_id=repository_id
    )

    # Step 2: Construct context from retrieved chunks
    result = build_context(
        chunks=chunks,
        max_context_chars=max_context_chars
    )

    return {
        "query": query,
        "repository_id": str(repository_id),
        "retrieved_chunks": len(chunks),
        "context": result["context"],
        "sources": result["sources"]
    }