
from __future__ import annotations

import ast
from pathlib import Path
from collections import defaultdict

from backend.vector_store.chroma_store import get_repository_chunks


HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def is_test_file(file_path: str) -> bool:
    """Identify test files that should not describe product functionality."""

    path = Path(file_path)
    parts = {part.lower() for part in path.parts}
    filename = path.name.lower()

    return (
        "tests" in parts
        or "__tests__" in parts
        or filename.startswith("test_")
        or filename.endswith("_test.py")
    )


def extract_api_routes(main_file: Path) -> list[dict]:
    """Extract actual FastAPI route definitions using Python AST."""

    if not main_file.exists():
        raise FileNotFoundError(
            f"API source file not found: {main_file}"
        )

    source = main_file.read_text(encoding="utf-8")
    tree = ast.parse(source)

    routes = []

    for node in ast.walk(tree):
        if not isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            continue

        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue

            function = decorator.func

            if not isinstance(function, ast.Attribute):
                continue

            if function.attr.lower() not in HTTP_METHODS:
                continue

            if not isinstance(function.value, ast.Name):
                continue

            if function.value.id != "app":
                continue

            if not decorator.args:
                continue

            path_argument = decorator.args[0]

            if not isinstance(path_argument, ast.Constant):
                continue

            if not isinstance(path_argument.value, str):
                continue

            response_model = None

            for keyword in decorator.keywords:
                if keyword.arg == "response_model":
                    response_model = ast.unparse(keyword.value)

            routes.append({
                "method": function.attr.upper(),
                "path": path_argument.value,
                "function_name": node.name,
                "start_line": node.lineno,
                "end_line": node.end_lineno,
                "response_model": response_model,
            })

    return sorted(
        routes,
        key=lambda route: route["start_line"]
    )


def extract_code_elements(chunks: list[dict]) -> list[dict]:
    """Group and deduplicate functions/classes across chunks."""

    grouped = defaultdict(list)

    for chunk in chunks:
        metadata = chunk.get("metadata", {})
        file_path = metadata.get("file_path", "")

        if not file_path or is_test_file(file_path):
            continue

        element_type = metadata.get("element_type")

        if element_type not in {"function", "class"}:
            continue

        element_name = metadata.get("element_name")

        if not element_name:
            continue

        key = (file_path, element_type, element_name)

        grouped[key].append({
            "start_line": metadata.get("start_line", 0),
            "end_line": metadata.get("end_line", 0),
            "start_byte": metadata.get("start_byte", 0),
            "end_byte": metadata.get("end_byte", 0),
            "content": chunk.get("content", ""),
        })

    elements = []

    for (file_path, element_type, element_name), records in grouped.items():

        unique_records = {
            (
                record["start_line"],
                record["end_line"],
                record["content"],
            ): record
            for record in records
        }

        ordered_records = sorted(
            unique_records.values(),
            key=lambda record: (
                record["start_line"],
                record["start_byte"],
            ),
        )

        elements.append({
            "file_path": file_path,
            "element_type": element_type,
            "element_name": element_name,
            "start_line": min(
                record["start_line"] for record in ordered_records
            ),
            "end_line": max(
                record["end_line"] for record in ordered_records
            ),
            "chunks": ordered_records,
        })

    return sorted(
        elements,
        key=lambda element: (
            element["file_path"],
            element["start_line"],
        ),
    )


def analyze_repository(
    repository_id: str | int,
    project_root: str | Path | None = None,
) -> dict:
    """
    Build a structured source analysis using existing indexed chunks
    and actual Python API route definitions.
    """

    if repository_id is None:
        raise ValueError("Repository ID is required")

    if project_root is None:
        project_root = Path(__file__).resolve().parents[2]
    else:
        project_root = Path(project_root)

    chunks = get_repository_chunks(repository_id)

    if not chunks:
        raise ValueError("Repository has not been indexed")

    eligible_chunks = [
        chunk for chunk in chunks
        if not is_test_file(
            chunk.get("metadata", {}).get("file_path", "")
        )
    ]

    if not eligible_chunks:
        raise ValueError("No eligible source chunks found")

    modules = defaultdict(list)

    for chunk in eligible_chunks:
        file_path = chunk["metadata"].get("file_path")

        if file_path:
            modules[file_path].append(chunk)

    code_elements = extract_code_elements(eligible_chunks)

    main_file = project_root / "backend" / "main.py"
    api_routes = extract_api_routes(main_file)

    return {
        "repository_id": str(repository_id),
        "modules": [
            {
                "file_path": file_path,
                "chunk_count": len(file_chunks),
                "element_count": sum(
                    1 for element in code_elements
                    if element["file_path"] == file_path
                ),
            }
            for file_path, file_chunks in sorted(modules.items())
        ],
        "elements": code_elements,
        "api_routes": api_routes,
        "statistics": {
            "total_chunks": len(eligible_chunks),
            "total_modules": len(modules),
            "total_elements": len(code_elements),
            "total_api_routes": len(api_routes),
        },
    }
