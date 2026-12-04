from backend.rag.prompt_builder import (
    SYSTEM_PROMPT,
    STRUCTURED_SYSTEM_PROMPT,
    build_prompt,
    build_structured_prompt,
)


def test_build_prompt():
    query = "Where is repository indexing performed?"

    context = """
[SOURCE 1]
File: backend/processing/indexer.py
Element: index_repository

def index_repository(files, repository_id):
    processed_chunks = process_repository(files)
    return replace_repository_chunks(processed_chunks, repository_id)
"""

    prompt = build_prompt(query, context)

    assert query in prompt
    assert context in prompt
    assert "source references" in prompt.lower()

    print("Prompt builder test passed!")


def test_empty_context():
    prompt = build_prompt(
        "Explain repository indexing",
        ""
    )

    assert "No relevant repository context was found." in prompt

    print("Empty context test passed!")


def test_invalid_query():
    try:
        build_prompt("", "Some context")
        assert False, "Expected ValueError"
    except ValueError:
        print("Invalid query test passed!")

def test_build_structured_prompt():
    query = "What steps does index_repository perform before storing chunks?"
    context = """
[SOURCE 1]
File: backend/processing/indexer.py
Element: index_repository

processed_chunks = process_repository(files)
stored_chunks = replace_repository_chunks(
    chunks=processed_chunks,
    repository_id=repository_id
)
"""

    prompt = build_structured_prompt(query, context)

    assert query in prompt
    assert context in prompt
    assert "source references" in prompt.lower()


def test_structured_prompt_rejects_empty_context():
    try:
        build_structured_prompt("Explain indexing", "")
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_structured_system_prompt_requires_complete_answers():
    prompt = STRUCTURED_SYSTEM_PROMPT.lower()

    assert "step" in prompt
    assert "all relevant" in prompt
    assert "source" in prompt

if __name__ == "__main__":
    test_build_prompt()
    test_empty_context()
    test_invalid_query()
