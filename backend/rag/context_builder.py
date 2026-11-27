
def build_context(
    chunks: list[dict],
    max_context_chars: int = 12000
) -> dict:
    """
    Construct structured context from retrieved code chunks.

    Returns:
        A dictionary containing:
        - context: formatted code context for the LLM
        - sources: source references for the retrieved chunks
    """

    if not isinstance(chunks, list):
        raise ValueError("Chunks must be a list")

    if max_context_chars <= 0:
        raise ValueError("max_context_chars must be positive")

    context_parts = []
    sources = []
    current_length = 0

    for index, chunk in enumerate(chunks, start=1):

        content = chunk.get("content")
        metadata = chunk.get("metadata") or {}

        if not isinstance(content, str) or not content.strip():
            continue

        file_path = metadata.get("file_path", "Unknown file")
        start_line = metadata.get("start_line")
        end_line = metadata.get("end_line")
        element_type = metadata.get("element_type", "code")
        element_name = metadata.get("element_name", "Unknown")

        source_header = (
            f"[SOURCE {index}]\n"
            f"File: {file_path}\n"
            f"Lines: {start_line}-{end_line}\n"
            f"Element: {element_type} {element_name}\n"
            f"Code:\n"
        )

        source_text = source_header + content + "\n"

        # Stop if the context budget is exceeded.
        if current_length + len(source_text) > max_context_chars:
            break

        context_parts.append(source_text)
        current_length += len(source_text)

        sources.append({
            "source_id": index,
            "file_path": file_path,
            "start_line": start_line,
            "end_line": end_line,
            "element_type": element_type,
            "element_name": element_name,
            "chunk_id": chunk.get("id"),
            "distance": chunk.get("distance")
        })

    return {
        "context": "\n".join(context_parts),
        "sources": sources
    }
