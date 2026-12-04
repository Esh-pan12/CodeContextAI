import asyncio
from unittest.mock import AsyncMock, patch

from backend.rag.structured_response import (
    parse_and_validate_response,
    verify_claim_evidence,
)


SOURCES = [
    {
        "source_id": 1,
        "file_path": "backend/vector_store/chroma_store.py",
        "start_line": 148,
        "end_line": 178,
    },
    {
        "source_id": 2,
        "file_path": "backend/processing/indexer.py",
        "start_line": 5,
        "end_line": 28,
    },
]


def test_valid_response():
    response = """
    {
        "claims": [
            {
                "text": "Repository indexing is performed by index_repository.",
                "source_ids": [2]
            }
        ]
    }
    """

    result = parse_and_validate_response(response, SOURCES)

    assert result["is_valid"] is True
    assert len(result["claims"]) == 1
    assert result["claims"][0]["sources"][0]["file_path"] == (
        "backend/processing/indexer.py"
    )


def test_invalid_source_id():
    response = """
    {
        "claims": [
            {
                "text": "The application uses Redis.",
                "source_ids": [99]
            }
        ]
    }
    """

    result = parse_and_validate_response(response, SOURCES)

    assert result["is_valid"] is False
    assert len(result["rejected_claims"]) == 1
    assert result["rejected_claims"][0]["invalid_source_ids"] == [99]


def test_missing_source_ids():
    response = """
    {
        "claims": [
            {
                "text": "Chunks are stored in ChromaDB.",
                "source_ids": []
            }
        ]
    }
    """

    result = parse_and_validate_response(response, SOURCES)

    assert result["is_valid"] is False
    assert len(result["rejected_claims"]) == 1


def test_malformed_json():
    response = '{"claims": [invalid JSON]}'

    result = parse_and_validate_response(response, SOURCES)

    assert result["is_valid"] is False
    assert result["claims"] == []
    assert result["error"] is not None


def test_empty_claims():
    response = '{"claims": []}'

    result = parse_and_validate_response(response, SOURCES)

    assert result["is_valid"] is False
    assert result["claims"] == []

def test_supported_claim_evidence():
    claim = {
        "text": (
            "replace_repository_chunks stores new chunks "
            "by calling add_chunks."
        ),
        "sources": [
            {
                "source_id": 1,
                "file_path": "backend/vector_store/chroma_store.py",
                "element_name": "replace_repository_chunks",
                "content": """
                def replace_repository_chunks(chunks, repository_id):
                    add_chunks(chunks, repository_id)
                """,
            }
        ],
    }

    with patch(
        "backend.rag.structured_response.generate_response",
        new_callable=AsyncMock,
    ) as mock_generate:
        result = asyncio.run(verify_claim_evidence(claim))

    assert result["supported"] is True
    assert result["supported_source_ids"] == [1]
    assert result["verification_method"] == "deterministic"

    # Direct call was verified without using the LLM.
    mock_generate.assert_not_awaited()

def test_llm_only_verification_method():
    claim = {
        "text": (
            "replace_repository_chunks removes stale chunks "
            "before storing replacements."
        ),
        "sources": [
            {
                "source_id": 1,
                "file_path": "backend/vector_store/chroma_store.py",
                "element_name": "replace_repository_chunks",
                "content": """
                def replace_repository_chunks(chunks, repository_id):
                    collection.delete(ids=stale_ids)
                    add_chunks(chunks, repository_id)
                """,
            }
        ],
    }

    mock_response = """
    {
        "supported": true,
        "reason": "The function deletes stale chunks before adding replacements."
    }
    """

    with patch(
        "backend.rag.structured_response.generate_response",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        result = asyncio.run(verify_claim_evidence(claim))

    assert result["supported"] is True
    assert result["verification_method"] == "llm_per_source_check"

def test_mixed_verification_method():
    claim = {
        "text": (
            "replace_repository_chunks calls add_chunks "
            "and removes stale chunks."
        ),
        "sources": [
            {
                "source_id": 1,
                "file_path": "backend/vector_store/chroma_store.py",
                "element_name": "replace_repository_chunks",
                "content": """
                def replace_repository_chunks(chunks, repository_id):
                    add_chunks(chunks, repository_id)
                """,
            },
            {
                "source_id": 2,
                "file_path": "backend/vector_store/chroma_store.py",
                "element_name": "replace_repository_chunks",
                "content": """
                def replace_repository_chunks(chunks, repository_id):
                    collection.delete(ids=stale_ids)
                """,
            },
        ],
    }

    mock_response = """
    {
        "supported": true,
        "reason": "The function deletes stale chunks."
    }
    """

    with patch(
        "backend.rag.structured_response.generate_response",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        result = asyncio.run(verify_claim_evidence(claim))

    assert result["supported"] is True
    assert result["supported_source_ids"] == [1, 2]
    assert result["verification_method"] == "mixed"


def test_irrelevant_citations_are_identified():
    claim = {
        "text": (
            "clean_repository_files calls clean_content "
            "to clean file contents."
        ),
        "sources": [
            {
                "source_id": 1,
                "file_path": "backend/processing/cleaner.py",
                "element_name": "clean_repository_files",
                "content": """
def clean_repository_files(files):
    cleaned_content = clean_content(file["content"])
    return cleaned_content
""",
            },
            {
                "source_id": 2,
                "file_path": "backend/github_app.py",
                "element_name": "fetch_repository_files",
                "content": """
async def fetch_repository_files(owner, repo):
    response = await client.get(url)
    response.raise_for_status()
""",
            },
        ],
    }

    mock_responses = [
    """
    {
        "supported": false,
        "reason": "The code only fetches files from GitHub."
    }
    """
    ]

    with patch(
        "backend.rag.structured_response.generate_response",
        new_callable=AsyncMock,
        side_effect=mock_responses,
    ):
        result = asyncio.run(verify_claim_evidence(claim))

    assert result["supported"] is True
    assert result["supported_source_ids"] == [1]
    assert result["unsupported_source_ids"] == [2]

def test_unsupported_behavior_claim():
    claim = {
        "text": (
            "replace_repository_chunks sends SMS notifications "
            "using the Twilio API."
        ),
        "sources": [
            {
                "source_id": 1,
                "file_path": "backend/vector_store/chroma_store.py",
                "element_name": "replace_repository_chunks",
                "content": """
                def replace_repository_chunks(chunks, repository_id):
                    add_chunks(chunks, repository_id)
                    collection.delete(ids=stale_ids)
                """,
            }
        ],
    }

    mock_response = """
    {
        "supported": false,
        "reason": "The code contains no SMS or Twilio functionality."
    }
    """

    with patch(
        "backend.rag.structured_response.generate_response",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        result = asyncio.run(verify_claim_evidence(claim))

    assert result["supported"] is False
    assert "replace_repository_chunks" in result["verified_functions"]


def test_transaction_claim_without_transaction_evidence():
    claim = {
        "text": (
            "replace_repository_chunks uses a database transaction "
            "to guarantee atomic updates."
        ),
        "sources": [
            {
                "source_id": 1,
                "file_path": "backend/vector_store/chroma_store.py",
                "element_name": "replace_repository_chunks",
                "content": """
def replace_repository_chunks(chunks, repository_id):
    add_chunks(
        chunks=chunks,
        repository_id=repository_id
    )

    existing = collection.get(
        where={"repository_id": repository_id},
        include=[]
    )

    existing_ids = set(existing["ids"])
    new_ids = generate_new_ids(chunks)

    stale_ids = list(existing_ids - new_ids)

    if stale_ids:
        collection.delete(ids=stale_ids)

    return len(chunks)
""",
            }
        ],
    }

    # Deliberately simulate an incorrect LLM judgment.
    mock_response = """
    {
        "supported": true,
        "reason": "The collection operations guarantee atomic updates."
    }
    """

    with patch(
        "backend.rag.structured_response.generate_response",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        result = asyncio.run(verify_claim_evidence(claim))

    # Python must reject the unsupported transaction claim.
    assert result["supported"] is False

def test_malformed_evidence_response():
    claim = {
        "text": "replace_repository_chunks stores repository chunks.",
        "sources": [
            {
                "source_id": 1,
                "file_path": "backend/vector_store/chroma_store.py",
                "element_name": "replace_repository_chunks",
                "content": """
                def replace_repository_chunks(chunks, repository_id):
                    add_chunks(chunks, repository_id)
                """,
            }
        ],
    }

    with patch(
        "backend.rag.structured_response.generate_response",
        new_callable=AsyncMock,
        return_value="This is not valid JSON",
    ):
        result = asyncio.run(verify_claim_evidence(claim))

    assert result["supported"] is False
    assert "Invalid evidence evaluation response." in result["reason"]


if __name__ == "__main__":
    test_valid_response()
    test_invalid_source_id()
    test_missing_source_ids()
    test_malformed_json()
    test_empty_claims()

    test_supported_claim_evidence()
    test_unsupported_behavior_claim()
    test_malformed_evidence_response()

    print("All structured response tests passed!")
