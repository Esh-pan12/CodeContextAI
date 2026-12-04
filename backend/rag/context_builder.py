
def _remove_verified_overlap(chunks: list[dict]) -> dict:
    """
    Prepare display content with verified overlapping bytes removed.

    Original chunk content is never modified.
    Returns a mapping of chunk positions to display content.
    """

    display_content = {
        index: chunk.get("content", "")
        for index, chunk in enumerate(chunks)
    }

    groups = {}

    for index, chunk in enumerate(chunks):
        metadata = chunk.get("metadata") or {}

        start = metadata.get("start_byte")
        end = metadata.get("end_byte")

        if (
            not isinstance(start, int)
            or isinstance(start, bool)
            or not isinstance(end, int)
            or isinstance(end, bool)
            or start < 0
            or end <= start
        ):
            continue

        content = chunk.get("content")

        if not isinstance(content, str) or not content:
            continue

        content_bytes = content.encode("utf-8")

        if len(content_bytes) != end - start:
            continue

        key = (
            metadata.get("file_path"),
            metadata.get("element_type"),
            metadata.get("element_name"),
        )

        groups.setdefault(key, []).append(
            (start, end, index, content_bytes)
        )

    for entries in groups.values():
        entries.sort(key=lambda item: (item[0], item[1]))

        previous_start = None
        previous_end = None
        previous_bytes = None

        for start, end, index, content_bytes in entries:

            if previous_end is None or start >= previous_end:
                previous_start = start
                previous_end = end
                previous_bytes = content_bytes
                continue

            overlap_length = min(previous_end, end) - start
            previous_offset = start - previous_start

            expected_overlap = previous_bytes[
                previous_offset:previous_offset + overlap_length
            ]

            actual_overlap = content_bytes[:overlap_length]

            # Trim only when the overlapping bytes match exactly.
            if (
                expected_overlap == actual_overlap
                and len(expected_overlap) == overlap_length
            ):
                new_content = content_bytes[overlap_length:]

                display_content[index] = new_content.decode("utf-8")

                # Extend the covered range if this chunk adds new bytes.
                if end > previous_end:
                    previous_bytes += new_content
                    previous_end = end

            else:
                # Never remove text when the overlap cannot be verified.
                previous_start = start
                previous_end = end
                previous_bytes = content_bytes

    return display_content


def build_context(
    chunks: list[dict],
    max_context_chars: int = 12000
) -> dict:
    """
    Construct structured context from retrieved code chunks.

    Returns:
        A dictionary containing:
        - context: formatted code context for the LLM
        - sources: original source references for citations
    """

    if not isinstance(chunks, list):
        raise ValueError("Chunks must be a list")

    if (
        not isinstance(max_context_chars, int)
        or isinstance(max_context_chars, bool)
        or max_context_chars <= 0
    ):
        raise ValueError("max_context_chars must be positive")

    context_parts = []
    sources = []
    current_length = 0

    display_content = _remove_verified_overlap(chunks)

    for chunk_index, chunk in enumerate(chunks):

        content = chunk.get("content")
        metadata = chunk.get("metadata") or {}

        if not isinstance(content, str) or not content.strip():
            continue

        index = len(sources) + 1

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

        context_code = display_content[chunk_index]

        source_text = source_header + context_code + "\n"

        if current_length + len(source_text) > max_context_chars:
            break

        context_parts.append(source_text)
        current_length += len(source_text)

        # Keep the original content for evidence verification.
        sources.append({
            "source_id": index,
            "file_path": file_path,
            "start_line": start_line,
            "end_line": end_line,
            "element_type": element_type,
            "element_name": element_name,
            "chunk_id": chunk.get("id"),
            "distance": chunk.get("distance"),
            "rrf_score": chunk.get("rrf_score"),
            "content": content,
            "start_byte": metadata.get("start_byte"),
            "end_byte": metadata.get("end_byte"),
        })

    return {
        "context": "\n".join(context_parts),
        "sources": sources
    }
