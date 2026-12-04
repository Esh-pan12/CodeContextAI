import os
from pathlib import Path

from backend.processing.cleaner import (
    should_process_file,
    IGNORED_DIRECTORIES,
)
from backend.processing.indexer import index_repository


PROJECT_ROOT = Path(__file__).resolve().parent
REPOSITORY_ID = 4

files = []

for current, dirs, filenames in os.walk(PROJECT_ROOT):
    dirs[:] = [
        directory
        for directory in dirs
        if directory not in IGNORED_DIRECTORIES
    ]

    for filename in filenames:
        path = Path(current) / filename
        relative_path = path.relative_to(PROJECT_ROOT).as_posix()

        if filename == "index_local_repository.py":
            continue

        if filename == ".env" or filename.startswith(".env."):
            continue

        size = path.stat().st_size

        if not should_process_file(relative_path, size):
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        files.append({
            "name": filename,
            "path": relative_path,
            "size": size,
            "content": content,
        })

print(f"Local files collected: {len(files)}")

result = index_repository(
    files=files,
    repository_id=REPOSITORY_ID,
)

print("\nLocal indexing completed:")
for key, value in result.items():
    print(f"{key}: {value}")