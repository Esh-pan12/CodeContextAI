
from pathlib import PurePosixPath


def extract_metadata(chunk: dict) -> dict:
    """
    Extract searchable metadata from a code chunk.
    """

    file_path = chunk.get("file_path", "")
    path = PurePosixPath(file_path)

    metadata = {
        "file_path": file_path,
        "file_name": path.name,
        "directory": str(path.parent),
        "file_extension": path.suffix,
        "language": chunk.get("language") or ("markdown" if path.suffix.lower() == ".md" else "unknown"),
        "element_type": chunk.get("type", chunk.get("element_type", "unknown")),
        "element_name": chunk.get("name", chunk.get("element_name", "unknown")),
        "start_line": int(chunk.get("start_line", 0)),
        "end_line": int(chunk.get("end_line", 0)),
        "start_byte": int(chunk.get("start_byte", 0)),
        "end_byte": int(chunk.get("end_byte", 0)),
        "chunk_index": int(chunk.get("chunk_index", 0)),
    }

    return metadata
