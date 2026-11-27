from backend.processing.pipeline import process_repository
from backend.vector_store.chroma_store import replace_repository_chunks


def index_repository(
    files: list[dict],
    repository_id: str | int
) -> dict:
    """
    Process repository files and store the resulting chunks in ChromaDB.
    """

    # Step 1: Process repository files.
    processed_chunks = process_repository(files)

    # Step 2: Store chunks and remove stale records.
    stored_count = replace_repository_chunks(
        chunks=processed_chunks,
        repository_id=repository_id
    )

    return {
        "repository_id": str(repository_id),
        "files_received": len(files),
        "chunks_processed": len(processed_chunks),
        "chunks_stored": stored_count,
        "status": "success"
    }