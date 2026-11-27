
from tree_sitter_language_pack import get_parser


# Supported languages and their grammar names
LANGUAGE_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".java": "java",
    ".cpp": "cpp",
    ".c": "c",
    ".h": "c",
    ".hpp": "cpp",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".php": "php",
}


# Node types representing functions
FUNCTION_NODE_TYPES = {
    "function_definition",
    "function_declaration",
    "method_definition",
    "method_declaration",
    "function_item",
    "method",
}


# Node types representing classes
CLASS_NODE_TYPES = {
    "class_definition",
    "class_declaration",
    "class_specifier",
}


def get_node_name(node, source_code):
    """Extract the name of a function or class."""

    for child in node.children:
        if child.type in {"identifier", "name", "type_identifier"}:
            return source_code[
                child.start_byte:child.end_byte
            ].decode("utf-8", errors="replace")

    return "anonymous"


def parse_code(content: str, language: str) -> dict:
    """Parse source code and extract functions and classes."""

    if not content:
        return {"language": language, "elements": []}

    parser = get_parser(language)

    source_bytes = content.encode("utf-8")
    tree = parser.parse(source_bytes)

    elements = []

    def traverse(node):
        if node.type in FUNCTION_NODE_TYPES:
            element_type = "function"
        elif node.type in CLASS_NODE_TYPES:
            element_type = "class"
        else:
            element_type = None

        if element_type:
            elements.append({
                "type": element_type,
                "name": get_node_name(node, source_bytes),
                "start_line": node.start_point.row + 1,
                "end_line": node.end_point.row + 1,
                "start_byte": node.start_byte,
                "end_byte": node.end_byte,
                "content": source_bytes[
                    node.start_byte:node.end_byte
                ].decode("utf-8", errors="replace"),
            })

        for child in node.children:
            traverse(child)

    traverse(tree.root_node)

    return {
        "language": language,
        "elements": elements,
    }


def parse_file(file: dict) -> dict:
    """Parse a cleaned repository file."""

    from pathlib import PurePosixPath

    path = file.get("path", "")
    extension = PurePosixPath(path).suffix.lower()
    language = LANGUAGE_MAP.get(extension)

    if not language:
        return {
            "file_path": path,
            "language": None,
            "elements": [],
        }

    result = parse_code(file.get("content", ""), language)
    result["file_path"] = path

    return result
