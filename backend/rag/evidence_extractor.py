import re
from tree_sitter_language_pack import get_parser

from backend.processing.parser import LANGUAGE_MAP


CALL_NODE_TYPES = {
    "call",
    "call_expression",
}

ASSIGNMENT_NODE_TYPES = {
    "assignment",
    "variable_declarator",
    "augmented_assignment",
}

RETURN_NODE_TYPES = {
    "return_statement",
}


def get_node_text(node, source_bytes: bytes) -> str:
    """Extract exact source text represented by a Tree-sitter node."""

    return source_bytes[
        node.start_byte:node.end_byte
    ].decode("utf-8", errors="replace")


def extract_evidence(content: str, file_path: str) -> dict:
    """
    Extract observable code evidence from Python,
    JavaScript and TypeScript source files.
    """

    from pathlib import PurePosixPath

    extension = PurePosixPath(file_path).suffix.lower()
    language = LANGUAGE_MAP.get(extension)

    if language not in {"python", "javascript", "typescript", "tsx"}:
        return {
            "language": language,
            "calls": [],
            "assignments": [],
            "returns": [],
            "conditions": [],
        }

    if not isinstance(content, str) or not content.strip():
        return {
            "language": language,
            "calls": [],
            "assignments": [],
            "returns": [],
            "conditions": [],
        }

    source_bytes = content.encode("utf-8")
    parser = get_parser(language)
    tree = parser.parse(source_bytes)

    evidence = {
        "language": language,
        "calls": [],
        "assignments": [],
        "returns": [],
        "conditions": [],
    }

    def traverse(node):

        if node.type in CALL_NODE_TYPES:
            function_node = node.child_by_field_name("function")

            if function_node:
                evidence["calls"].append({
                    "name": get_node_text(
                        function_node,
                        source_bytes
                    ),
                    "code": get_node_text(
                        node,
                        source_bytes
                    ),
                    "line": node.start_point.row + 1,
                })

        elif node.type in ASSIGNMENT_NODE_TYPES:
            evidence["assignments"].append({
                "code": get_node_text(
                    node,
                    source_bytes
                ),
                "line": node.start_point.row + 1,
            })

        elif node.type in RETURN_NODE_TYPES:
            evidence["returns"].append({
                "code": get_node_text(
                    node,
                    source_bytes
                ),
                "line": node.start_point.row + 1,
            })

        elif node.type in {
            "if_statement",
            "elif_clause",
            "if_expression",
        }:
            evidence["conditions"].append({
                "code": get_node_text(
                    node,
                    source_bytes
                ),
                "line": node.start_point.row + 1,
            })

        for child in node.children:
            traverse(child)

    traverse(tree.root_node)

    return evidence


def verify_direct_call_claim(
    claim_text: str,
    content: str,
    file_path: str,
) -> dict | None:
    """
    Verify claims that explicitly describe a function call.

    This proves that the named function is called in the
    supplied source. It does not prove its internal behaviour.
    """

    relationship_words = {
        "call", "calls", "calling", "called",
        "invoke", "invokes", "invoked",
        "using", "uses", "via",
    }
    negation_words = {
        "not", "never", "no", "without",
        "cannot", "can't", "doesn't",
        "isn't", "aren't", "wasn't",
        "weren't", "don't", "doesnt",
    }
    claim_words = set(
        re.findall(r"[a-zA-Z_]+", claim_text.lower())
    )
    # Leave negated claims to the LLM verifier.
    if claim_words.intersection(negation_words):
        return None
    if not relationship_words.intersection(claim_words):
        return None

    evidence = extract_evidence(content, file_path)

    for call in evidence["calls"]:
        call_name = call["name"]
        terminal_name = call_name.split(".")[-1]

        names_to_check = {call_name, terminal_name}

        for name in names_to_check:
            pattern = (
                rf"(?<![\w$]){re.escape(name)}(?![\w$])"
            )

            if re.search(pattern, claim_text):
                return call

    return None
