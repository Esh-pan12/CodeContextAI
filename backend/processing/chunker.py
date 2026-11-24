
from transformers import BertTokenizerFast


# Embedding model configuration
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

MODEL_MAX_TOKENS = 256
MAX_CHUNK_TOKENS = 200
OVERLAP_TOKENS = 30


# Load tokenizer only when required
_tokenizer = None


def get_tokenizer():
    """Load and reuse the embedding model's fast tokenizer."""

    global _tokenizer

    if _tokenizer is None:
        _tokenizer = BertTokenizerFast.from_pretrained(
            EMBEDDING_MODEL
        )

    return _tokenizer


def count_tokens(content: str) -> int:
    """Count tokens using the embedding model's tokenizer."""

    if not content:
        return 0

    tokenizer = get_tokenizer()

    encoded = tokenizer(
        content,
        add_special_tokens=False,
        truncation=False
    )

    return len(encoded["input_ids"])


def split_oversized_element(
    element: dict,
    max_tokens: int = MAX_CHUNK_TOKENS,
    overlap: int = OVERLAP_TOKENS
) -> list:
    """Split oversized code elements into overlapping token chunks."""

    if max_tokens <= 0 or max_tokens > MODEL_MAX_TOKENS:
        raise ValueError(
            f"max_tokens must be between 1 and {MODEL_MAX_TOKENS}"
        )

    if overlap < 0 or overlap >= max_tokens:
        raise ValueError("overlap must be smaller than max_tokens")

    content = element.get("content", "")

    if not content:
        return []

    tokenizer = get_tokenizer()

    encoded = tokenizer(
        content,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False
    )

    offsets = encoded["offset_mapping"]
    total_tokens = len(encoded["input_ids"])

    if total_tokens == 0:
        return []

    # Preserve elements that fit within the limit.
    if total_tokens <= max_tokens:
        return [{
            **element,
            "token_count": total_tokens,
            "is_split": False
        }]

    chunks = []
    start_token = 0

    while start_token < total_tokens:

        end_token = min(
            start_token + max_tokens,
            total_tokens
        )

        start_char = (
            0 if start_token == 0
            else offsets[start_token][0]
        )

        end_char = offsets[end_token - 1][1]

        chunk_content = content[start_char:end_char]
        actual_tokens = count_tokens(chunk_content)

        # Ensure the actual extracted text fits.
        while actual_tokens > max_tokens and end_token > start_token + 1:

            end_token -= 1
            end_char = offsets[end_token - 1][1]

            chunk_content = content[start_char:end_char]
            actual_tokens = count_tokens(chunk_content)

        if actual_tokens > max_tokens:
            raise ValueError("Unable to create a chunk within token limit")

        # Calculate source line positions.
        start_line = (
            element.get("start_line", 1)
            + content[:start_char].count("\n")
        )

        end_line = (
            element.get("start_line", 1)
            + content[:end_char].count("\n")
        )

        # Calculate original UTF-8 byte positions.
        base_byte = element.get("start_byte", 0)

        start_byte = (
            base_byte
            + len(content[:start_char].encode("utf-8"))
        )

        end_byte = (
            base_byte
            + len(content[:end_char].encode("utf-8"))
        )

        chunks.append({
            **element,
            "content": chunk_content,
            "start_line": start_line,
            "end_line": end_line,
            "start_byte": start_byte,
            "end_byte": end_byte,
            "token_count": actual_tokens,
            "is_split": True
        })

        if end_token == total_tokens:
            break

        start_token = max(
            start_token + 1,
            end_token - overlap
        )

    return chunks


def chunk_file(
    parsed_file: dict,
    source_content: str = None,
    max_tokens: int = MAX_CHUNK_TOKENS,
    overlap: int = OVERLAP_TOKENS
) -> list:
    """Create structure-aware chunks from a parsed repository file."""

    if max_tokens <= 0 or max_tokens > MODEL_MAX_TOKENS:
        raise ValueError(
            f"max_tokens must be between 1 and {MODEL_MAX_TOKENS}"
        )

    if overlap < 0 or overlap >= max_tokens:
        raise ValueError("overlap must be smaller than max_tokens")

    file_path = parsed_file.get("file_path", "")
    language = parsed_file.get("language")

    elements = parsed_file.get("elements", [])

    chunks = []

    # Fallback for files without detected structures.
    if not elements and source_content:
        elements = [{
            "type": "file",
            "name": file_path,
            "start_line": 1,
            "end_line": source_content.count("\n") + 1,
            "start_byte": 0,
            "end_byte": len(source_content.encode("utf-8")),
            "content": source_content
        }]

    for element in elements:

        element_chunks = split_oversized_element(
            element,
            max_tokens=max_tokens,
            overlap=overlap
        )

        for chunk in element_chunks:

            chunk["file_path"] = file_path
            chunk["language"] = language
            chunk["chunk_index"] = len(chunks)

            chunks.append(chunk)

    return chunks
