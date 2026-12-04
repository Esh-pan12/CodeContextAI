
from pathlib import PurePosixPath


# Directories that should not be processed
IGNORED_DIRECTORIES = {
    "node_modules",
    ".git",
    ".next",
    ".venv",
    ".venv-linux",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "coverage",
    ".idea",
    ".vscode",
    "vendor",
    "target",
    ".pytest_cache",
}

# File extensions supported by our initial pipeline
SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".java", ".cpp", ".c", ".h", ".hpp",
    ".cs", ".go", ".rs", ".php",
    ".rb", ".swift", ".kt", ".kts",
    ".html", ".css", ".scss",
    ".sql", ".json", ".yaml", ".yml",
    ".md",
}

# Files that should always be ignored
IGNORED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "pipfile.lock",
    "cargo.lock",
}

MAX_FILE_SIZE = 500 * 1024  # 500 KB


def should_process_file(path: str, size: int | None = None) -> bool:
    """Check whether a repository file should be processed."""

    file_path = PurePosixPath(path)

    # Ignore files inside unwanted directories
    if any(part in IGNORED_DIRECTORIES for part in file_path.parts):
        return False

    # Ignore unwanted files
    if file_path.name in IGNORED_FILES:
        return False

    # Check supported extensions
    if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return False

    # Ignore oversized files
    if size is not None and size > MAX_FILE_SIZE:
        return False

    return True


def clean_content(content: str) -> str:
    """Normalize source-code content."""

    if not content:
        return ""

    # Remove null characters
    content = content.replace("\x00", "")

    # Normalize line endings
    content = content.replace("\r\n", "\n").replace("\r", "\n")

    # Remove trailing whitespace from each line
    lines = [line.rstrip() for line in content.split("\n")]

    # Remove unnecessary blank lines at beginning and end
    content = "\n".join(lines).strip()

    return content


def clean_repository_files(files: list[dict]) -> list[dict]:
    """Filter and clean repository files."""

    cleaned_files = []

    for file in files:
        path = file.get("path", "")
        size = file.get("size")
        content = file.get("content", "")

        if not should_process_file(path, size):
            continue

        if not isinstance(content, str):
            continue

        cleaned_content = clean_content(content)

        if not cleaned_content:
            continue

        cleaned_files.append({
            **file,
            "content": cleaned_content,
        })

    return cleaned_files
