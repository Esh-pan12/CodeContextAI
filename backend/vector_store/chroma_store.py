from functools import lru_cache
from pathlib import Path
import hashlib
import math

import chromadb

from backend.processing.embedder import (
    EMBEDDING_DIMENSION,
    generate_embedding,
)


# Store the database inside the project.
CHROMA_DATA_PATH = Path(__file__).resolve().parent / "chroma_data"

COLLECTION_NAME = "code_chunks"


@lru_cache(maxsize=1)
def get_chroma_client():
    """Initialize and reuse the persistent ChromaDB client."""

    CHROMA_DATA_PATH.mkdir(parents=True, exist_ok=True)

    return chromadb.PersistentClient(
        path=str(CHROMA_DATA_PATH)
    )


def get_collection():
    """Create or retrieve the code chunks collection."""

    client = get_chroma_client()

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    return collection


def generate_chunk_id(
    repository_id: str | int,
    file_path: str,
    chunk_index: int
) -> str:
    """Generate a deterministic unique ID for each repository chunk."""

    raw_id = f"{repository_id}:{file_path}:{chunk_index}"

    return hashlib.sha256(raw_id.encode("utf-8")).hexdigest()


def add_chunks(
    chunks: list[dict],
    repository_id: str | int,
    batch_size: int = 100
) -> int:
    """Insert or update repository chunks in ChromaDB."""

    if batch_size <= 0:
        raise ValueError("batch_size must be positive")

    if not chunks:
        return 0

    collection = get_collection()
    repository_id = str(repository_id)

    ids = []
    documents = []
    embeddings = []
    metadatas = []

    for chunk in chunks:
        content = chunk.get("content")
        metadata = chunk.get("metadata")
        embedding = chunk.get("embedding")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Chunk content cannot be empty")

        if not isinstance(metadata, dict):
            raise ValueError("Chunk metadata must be a dictionary")

        if not isinstance(embedding, list):
            raise ValueError("Chunk embedding must be a list")

        if len(embedding) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"Expected {EMBEDDING_DIMENSION} dimensions, "
                f"received {len(embedding)}"
            )

        if not all(
            isinstance(value, (int, float))
            and math.isfinite(value)
            for value in embedding
        ):
            raise ValueError("Embedding contains invalid values")

        stored_metadata = {
            **metadata,
            "repository_id": repository_id
        }

        if not all(
            isinstance(value, (str, int, float, bool))
            for value in stored_metadata.values()
        ):
            raise ValueError("Metadata contains unsupported values")

        chunk_id = generate_chunk_id(
            repository_id,
            metadata["file_path"],
            metadata["chunk_index"]
        )

        ids.append(chunk_id)
        documents.append(content)
        embeddings.append([float(value) for value in embedding])
        metadatas.append(stored_metadata)

    for start in range(0, len(chunks), batch_size):
        end = start + batch_size

        collection.upsert(
            ids=ids[start:end],
            documents=documents[start:end],
            embeddings=embeddings[start:end],
            metadatas=metadatas[start:end]
        )

    return len(chunks)


def delete_repository(repository_id: str | int) -> None:
    """Delete all indexed chunks belonging to a repository."""

    collection = get_collection()

    collection.delete(
        where={"repository_id": str(repository_id)}
    )

def replace_repository_chunks(
    chunks: list[dict],
    repository_id: str | int,
    batch_size: int = 100
) -> int:
    """Replace a repository's indexed chunks and remove stale records."""

    collection = get_collection()
    repository_id = str(repository_id)

    # Store the new chunks first.
    add_chunks(
        chunks=chunks,
        repository_id=repository_id,
        batch_size=batch_size
    )

    # Get the IDs of all currently indexed chunks for this repository.
    existing = collection.get(
        where={"repository_id": repository_id},
        include=[]
    )

    existing_ids = set(existing["ids"])

    # Generate IDs that should exist after replacement.
    new_ids = {
        generate_chunk_id(
            repository_id,
            chunk["metadata"]["file_path"],
            chunk["metadata"]["chunk_index"]
        )
        for chunk in chunks
    }

    # Identify chunks that are no longer present.
    stale_ids = list(existing_ids - new_ids)

    # Delete outdated chunks.
    if stale_ids:
        collection.delete(ids=stale_ids)

    return len(chunks)

def search_chunks(
    query: str,
    n_results: int = 5,
    repository_id: str | int | None = None
) -> list[dict]:
    """Find code chunks semantically similar to a query."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty")

    if n_results <= 0:
        raise ValueError("n_results must be positive")

    collection = get_collection()

    if collection.count() == 0:
        return []

    # Convert the user's query into an embedding.
    query_embedding = generate_embedding(query)

    # Apply repository-specific filtering when requested.
    where_filter = None

    if repository_id is not None:
        where_filter = {
            "repository_id": str(repository_id)
        }

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where=where_filter,
        include=["documents", "metadatas", "distances"]
    )

    search_results = []

    for i in range(len(results["ids"][0])):
        search_results.append({
            "id": results["ids"][0][i],
            "content": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i]
        })

    return search_results


def keyword_search_chunks(
    query: str,
    n_results: int = 5,
    repository_id: str | int | None = None
) -> list[dict]:
    """Find code chunks using keyword and exact identifier matching."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty")

    if n_results <= 0:
        raise ValueError("n_results must be positive")

    collection = get_collection()

    if collection.count() == 0:
        return []

    where_filter = None

    if repository_id is not None:
        where_filter = {
            "repository_id": str(repository_id)
        }

    results = collection.get(
        where=where_filter,
        include=["documents", "metadatas"]
    )

    query_terms = query.lower().split()
    ranked_results = []

    for i, content in enumerate(results["documents"]):
        metadata = results["metadatas"][i] or {}
        content_lower = content.lower()

        file_path = metadata.get("file_path", "").lower()
        element_name = metadata.get("element_name", "").lower()

        # Count query terms found in code, file path and element name.
        content_matches = sum(
            1 for term in query_terms if term in content_lower
        )

        path_matches = sum(
            1 for term in query_terms if term in file_path
        )

        name_matches = sum(
            1 for term in query_terms if term in element_name
        )

        score = (
            content_matches
            + (path_matches * 2)
            + (name_matches * 3)
        )

        if score == 0:
            continue

        ranked_results.append({
            "id": results["ids"][i],
            "content": content,
            "metadata": metadata,
            "keyword_score": score
        })

    ranked_results.sort(
        key=lambda item: item["keyword_score"],
        reverse=True
    )

    return ranked_results[:n_results]
