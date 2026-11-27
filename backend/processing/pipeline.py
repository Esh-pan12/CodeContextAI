
from backend.processing.cleaner import clean_repository_files
from backend.processing.parser import parse_file
from backend.processing.chunker import chunk_file
from backend.processing.metadata import extract_metadata
from backend.processing.embedder import generate_embeddings


def process_repository(files: list[dict]) -> list[dict]:
    """
    Process repository files through the complete pipeline.

    Returns code chunks with metadata and embeddings.
    """

    # Step 1: Clean repository files
    cleaned_files = clean_repository_files(files)

    all_chunks = []

    # Step 2 and 3: Parse files and generate chunks
    for file in cleaned_files:
        parsed_file = parse_file(file)

        chunks = chunk_file(
            parsed_file,
            source_content=file["content"]
        )

        all_chunks.extend(chunks)

    if not all_chunks:
        return []

    # Step 4: Extract metadata
    metadata_list = [
        extract_metadata(chunk)
        for chunk in all_chunks
    ]

    # Step 5: Generate embeddings in batches
    contents = [
        chunk["content"]
        for chunk in all_chunks
    ]

    embeddings = generate_embeddings(contents)

    # Step 6: Combine processed data
    processed_chunks = []

    for chunk, metadata, embedding in zip(
        all_chunks,
        metadata_list,
        embeddings
    ):
        processed_chunks.append({
            "content": chunk["content"],
            "metadata": metadata,
            "embedding": embedding
        })

    return processed_chunks
