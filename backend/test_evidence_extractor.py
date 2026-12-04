
import pytest

from backend.rag.evidence_extractor import (
    extract_evidence,
    verify_direct_call_claim,
)


@pytest.mark.parametrize(
    "file_path, code, expected_name",
    [
        (
            "cleaner.py",
            "cleaned = clean_content(content)",
            "clean_content",
        ),
        (
            "cleaner.js",
            "const cleaned = cleanContent(content);",
            "cleanContent",
        ),
        (
            "cleaner.ts",
            "const cleaned: string = cleanContent(content);",
            "cleanContent",
        ),
    ],
)
def test_extract_function_calls(file_path, code, expected_name):
    result = extract_evidence(code, file_path)

    assert len(result["calls"]) == 1
    assert result["calls"][0]["name"] == expected_name


def test_extract_assignments():
    result = extract_evidence(
        "cleaned = clean_content(content)",
        "cleaner.py",
    )

    assert len(result["assignments"]) == 1


def test_extract_return_statements():
    result = extract_evidence(
        "def clean():\n    return None\n    return True",
        "cleaner.py",
    )

    assert len(result["returns"]) == 2


def test_extract_conditions():
    result = extract_evidence(
        "if not cleaned:\n    return None",
        "cleaner.py",
    )

    assert len(result["conditions"]) == 1


def test_direct_call_claim_is_verified():
    code = "cleaned = clean_content(content)"

    result = verify_direct_call_claim(
        "The function calls clean_content to clean content.",
        code,
        "cleaner.py",
    )

    assert result is not None
    assert result["name"] == "clean_content"


def test_negated_claim_is_not_automatically_verified():
    result = verify_direct_call_claim(
        "The function does not call clean_content.",
        "cleaned = clean_content(content)",
        "cleaner.py",
    )

    assert result is None


def test_missing_function_call_is_rejected():
    result = verify_direct_call_claim(
        "The function calls clean_content.",
        "return content",
        "cleaner.py",
    )

    assert result is None

def test_called_function_claim_is_verified():
    content = """
def clean_content(content):
    return content.strip()

cleaned = clean_content(content)
"""

    result = verify_direct_call_claim(
        claim_text="The clean_content function is called to clean the content.",
        content=content,
        file_path="cleaner.py",
    )

    assert result is not None
    assert result["name"] == "clean_content"
