
from collections import defaultdict
from pathlib import PurePosixPath

from backend.documentation.source_analyzer import analyze_repository


LANGUAGE_MAP = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript (JSX)",
    ".ts": "TypeScript",
    ".tsx": "TypeScript (TSX)",
    ".java": "Java",
    ".cpp": "C++",
    ".c": "C",
    ".h": "C/C++ Header",
    ".hpp": "C++ Header",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
}


def get_language(file_path: str) -> str:
    """Identify the programming language from the file extension."""

    extension = PurePosixPath(file_path).suffix.lower()
    return LANGUAGE_MAP.get(extension, "Unknown")


def generate_module_documentation(
    repository_id: str | int,
    repository_name: str,
) -> dict:
    """
    Generate deterministic Markdown documentation for repository modules.

    Documentation is based on indexed source analysis.
    No LLM-generated or unverified descriptions are included.
    """

    if repository_id is None:
        raise ValueError("Repository ID is required")

    if not repository_name or not repository_name.strip():
        raise ValueError("Repository name is required")

    # Step 1: Analyze the indexed repository.
    analysis = analyze_repository(repository_id)

    modules = analysis.get("modules", [])
    elements = analysis.get("elements", [])
    api_routes = analysis.get("api_routes", [])
    statistics = analysis.get("statistics", {})

    if not modules:
        raise ValueError(
            "No repository modules found. Index the repository first."
        )

    # Step 2: Group extracted functions and classes by file.
    elements_by_file = defaultdict(list)

    for element in elements:
        file_path = element.get("file_path")

        if file_path:
            elements_by_file[file_path].append(element)

    # Sort elements by their source line numbers.
    for file_path in elements_by_file:
        elements_by_file[file_path].sort(
            key=lambda item: (
                item.get("start_line", 0),
                item.get("end_line", 0),
                item.get("element_name", ""),
            )
        )

    # Step 3: Group API routes by their source module.
    routes_by_file = defaultdict(list)

    for route in api_routes:
        routes_by_file["backend/main.py"].append(route)

    # Step 4: Start constructing the Markdown document.
    lines = [
        "# Module Documentation",
        "",
        f"**Project:** {repository_name}",
        "",
        "## 1. Introduction",
        "",
        (
            "This document provides a source-based inventory of the "
            "modules identified in the indexed repository."
        ),
        "",
        (
            "It includes module paths, programming languages, indexed "
            "chunk counts, extracted functions and classes, source "
            "line references, and detected API routes."
        ),
        "",
        "## 2. Repository Analysis Summary",
        "",
        f"- **Total modules:** {statistics.get('total_modules', len(modules))}",
        f"- **Total extracted elements:** {statistics.get('total_elements', len(elements))}",
        f"- **Total API routes:** {statistics.get('total_api_routes', len(api_routes))}",
        "",
        "## 3. Module Details",
        "",
    ]

    # Step 5: Generate a section for every analyzed module.
    sorted_modules = sorted(
        modules,
        key=lambda module: module.get("file_path", ""),
    )

    for index, module in enumerate(sorted_modules, start=1):
        file_path = module.get("file_path", "Unknown file")
        language = get_language(file_path)

        chunk_count = module.get("chunk_count", 0)

        module_elements = elements_by_file.get(file_path, [])
        module_routes = routes_by_file.get(file_path, [])

        lines.extend([
            f"### 3.{index} `{file_path}`",
            "",
            f"- **Language:** {language}",
            f"- **Indexed chunks:** {chunk_count}",
            f"- **Extracted functions/classes:** {len(module_elements)}",
            "",
        ])

        # List extracted functions and classes.
        lines.append("#### Extracted Functions and Classes")
        lines.append("")

        if module_elements:
            for element in module_elements:
                element_type = element.get(
                    "element_type", "code element"
                ).capitalize()

                element_name = element.get(
                    "element_name", "Unnamed"
                )

                start_line = element.get("start_line", "?")
                end_line = element.get("end_line", "?")

                lines.append(
                    f"- **{element_type}:** `{element_name}` "
                    f"(Lines {start_line}-{end_line})"
                )
        else:
            lines.append(
                "No functions or classes were extracted "
                "from the indexed source for this module."
            )

        lines.append("")

        # Include API routes found in backend/main.py.
        if module_routes:
            lines.append("#### API Routes")
            lines.append("")

            for route in module_routes:
                method = route.get("method", "UNKNOWN")
                path = route.get("path", "Unknown path")
                function_name = route.get(
                    "function_name", "Unknown function"
                )
                start_line = route.get("start_line", "?")
                end_line = route.get("end_line", "?")

                lines.append(
                    f"- **{method} {path}** — "
                    f"`{function_name}` "
                    f"(Lines {start_line}-{end_line})"
                )

            lines.append("")

    # Step 6: Add documentation scope and limitations.
    lines.extend([
        "## 4. Documentation Scope and Limitations",
        "",
        "- Module information is derived from indexed repository source.",
        "- Function and class names are extracted from parsed code.",
        "- Line references correspond to the indexed source metadata.",
        "- API routes are extracted from the FastAPI application source.",
        (
            "- This document does not claim that a module implements "
            "functionality solely because of its filename."
        ),
        (
            "- Detailed behavioral descriptions are not inferred "
            "when the available structural analysis cannot establish them."
        ),
        "",
        "---",
        "",
        "*Generated by CodeContext AI from the indexed repository snapshot.*",
    ])

    # Step 7: Return the generated document and metadata.
    content = "\n".join(lines)

    return {
        "repository_id": str(repository_id),
        "repository_name": repository_name,
        "document_type": "module_documentation",
        "content": content,
        "included_modules": [
            module.get("file_path")
            for module in sorted_modules
        ],
        "module_count": len(modules),
        "element_count": len(elements),
        "api_route_count": len(api_routes),
    }
