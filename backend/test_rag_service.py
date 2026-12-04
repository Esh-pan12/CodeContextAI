import asyncio
from unittest.mock import AsyncMock, patch
from backend.rag.rag_service import (
    retrieve_context,
    answer_repository_question,
    has_query_evidence,
    hybrid_search_chunks,
)

def test_query_evidence_with_relevant_identifier():
    context = """
    def index_repository(files, repository_id):
        pass
    """

    assert has_query_evidence(
        "How does index_repository work?",
        context,
    ) is True


def test_query_evidence_with_only_generic_overlap():
    context = """
    def index_repository(files, repository_id):
        pass
    """

    assert has_query_evidence(
        "How does authentication work in the repository?",
        context,
    ) is False


def test_query_evidence_with_unsupported_feature():
    context = """
    def index_repository(files, repository_id):
        pass
    """

    assert has_query_evidence(
        "Does index_repository send SMS notifications?",
        context,
    ) is True


def test_query_evidence_with_no_overlap():
    context = """
    def index_repository(files, repository_id):
        pass
    """

    assert has_query_evidence(
        "How does facial recognition work?",
        context,
    ) is False

SOURCES = [
    {
        "source_id": 1,
        "file_path": "backend/processing/indexer.py",
        "element_name": "index_repository",
        "content": "def index_repository(files, repository_id): pass",
        "start_line": 5,
        "end_line": 28,
    },
]

RETRIEVAL = {
    "context": (
        "[SOURCE 1]\n"
        "Code: def index_repository(files, repository_id): pass"
    ),
    "sources": SOURCES,
    "retrieved_chunks": 1,
}

def test_retrieve_context():
    # Replace this with the actual database ID
    # of your indexed CodeContextAI repository.
    repository_id = 4

    result = retrieve_context(
        query="index_repository",
        repository_id=4,
        n_results=5
    )

    print("\nRetrieved chunks:", result["retrieved_chunks"])
    print("\nGenerated context:\n")
    print(result["context"])

    print("\nSources:")
    for source in result["sources"]:
        print(source)

    assert result["query"]
    assert result["repository_id"] == str(repository_id)
    assert isinstance(result["context"], str)
    assert isinstance(result["sources"], list)

    print("\nRAG retrieval test passed!")

def test_all_claims_supported():

    validation = {
        "is_valid": True,
        "claims": [
            {
                "text": "Repository indexing is performed by index_repository.",
                "source_ids": [1],
                "sources": SOURCES,
            }
        ],
        "rejected_claims": [],
        "error": None,
    }

    evidence_result = {
    "supported": True,
    "supported_source_ids": [1],
    "unsupported_source_ids": [],
    "reason": "The source code supports the claim.",
    "verification_method": "llm_per_source_check",
    "verified_functions": ["index_repository"],
    }

    with (
        patch(
            "backend.rag.rag_service.retrieve_context",
            return_value=RETRIEVAL,
        ),
        patch(
            "backend.rag.rag_service.has_query_evidence",
            return_value=True,
        ),
        patch(
            "backend.rag.rag_service.generate_response",
            new_callable=AsyncMock,
            return_value='{"claims": []}',
        ),
        patch(
            "backend.rag.rag_service.parse_and_validate_response",
            return_value=validation,
        ),
        patch(
            "backend.rag.rag_service.verify_claim_evidence",
            new_callable=AsyncMock,
            return_value=evidence_result,
        ),
    ):
        result = asyncio.run(
            answer_repository_question(
                query="How is repository indexing performed?",
                repository_id=4,
            )
        )

    assert result["evidence_found"] is True
    assert result["structured_validation"]["is_valid"] is True
    assert len(result["claims"]) == 1
    assert len(result["sources"]) == 1

    print("All supported claims test passed!")

def test_all_claims_rejected():

    validation = {
        "is_valid": True,
        "claims": [
            {
                "text": (
                    "index_repository sends SMS notifications "
                    "using Twilio."
                ),
                "source_ids": [1],
                "sources": SOURCES,
            }
        ],
        "rejected_claims": [],
        "error": None,
    }

    evidence_result = {
        "supported": False,
        "reason": "The source code contains no SMS or Twilio functionality.",
        "verification_method": "llm_behavior_check",
        "verified_functions": ["index_repository"],
    }

    with (
        patch(
            "backend.rag.rag_service.retrieve_context",
            return_value=RETRIEVAL,
        ),
        patch(
            "backend.rag.rag_service.has_query_evidence",
            return_value=True,
        ),
        patch(
            "backend.rag.rag_service.generate_response",
            new_callable=AsyncMock,
            return_value='{"claims": []}',
        ),
        patch(
            "backend.rag.rag_service.parse_and_validate_response",
            return_value=validation,
        ),
        patch(
            "backend.rag.rag_service.verify_claim_evidence",
            new_callable=AsyncMock,
            return_value=evidence_result,
        ),
    ):
        result = asyncio.run(
            answer_repository_question(
                query="Does index_repository send SMS notifications?",
                repository_id=4,
            )
        )

    assert result["evidence_found"] is False
    assert result["structured_validation"]["is_valid"] is False
    assert len(result["claims"]) == 0
    assert len(result["sources"]) == 0
    assert len(result["structured_validation"]["rejected_claims"]) == 1

    print("All rejected claims test passed!")

def test_mixed_claims():

    validation = {
        "is_valid": True,
        "claims": [
            {
                "text": "Repository indexing is performed by index_repository.",
                "source_ids": [1],
                "sources": SOURCES,
            },
            {
                "text": "index_repository sends SMS notifications using Twilio.",
                "source_ids": [1],
                "sources": SOURCES,
            },
        ],
        "rejected_claims": [],
        "error": None,
    }

    evidence_results = [
    {
        "supported": True,
        "supported_source_ids": [1],
        "unsupported_source_ids": [],
        "reason": "The source code supports repository indexing.",
        "verification_method": "llm_per_source_check",
        "verified_functions": ["index_repository"],
    },
    {
        "supported": False,
        "supported_source_ids": [],
        "unsupported_source_ids": [1],
        "reason": "No SMS or Twilio functionality exists in the source.",
        "verification_method": "llm_per_source_check",
        "verified_functions": ["index_repository"],
    },
    ]

    with (
        patch(
            "backend.rag.rag_service.retrieve_context",
            return_value=RETRIEVAL,
        ),
        patch(
            "backend.rag.rag_service.has_query_evidence",
            return_value=True,
        ),
        patch(
            "backend.rag.rag_service.generate_response",
            new_callable=AsyncMock,
            return_value='{"claims": []}',
        ),
        patch(
            "backend.rag.rag_service.parse_and_validate_response",
            return_value=validation,
        ),
        patch(
            "backend.rag.rag_service.verify_claim_evidence",
            new_callable=AsyncMock,
            side_effect=evidence_results,
        ),
    ):
        result = asyncio.run(
            answer_repository_question(
                query="Explain repository indexing and SMS notifications.",
                repository_id=4,
            )
        )

    assert len(result["claims"]) == 1
    assert len(result["sources"]) == 1

    assert "repository indexing" in result["claims"][0]["text"].lower()

    assert result["evidence_found"] is True
    assert result["structured_validation"]["is_valid"] is False

    assert len(result["structured_validation"]["rejected_claims"]) == 1

    print("Mixed claims test passed!")

def test_insufficient_query_evidence():

    with (
        patch(
            "backend.rag.rag_service.retrieve_context",
            return_value=RETRIEVAL,
        ),
        patch(
            "backend.rag.rag_service.has_query_evidence",
            return_value=False,
        ),
        patch(
            "backend.rag.rag_service.generate_response",
            new_callable=AsyncMock,
        ) as mock_generate,
    ):
        result = asyncio.run(
            answer_repository_question(
                query="Does this repository support facial recognition?",
                repository_id=4,
            )
        )

    assert result["evidence_found"] is False
    assert result["claims"] == []
    assert result["sources"] == []

    assert result["structured_validation"]["is_valid"] is False

    assert result["structured_validation"]["error"] == (
        "Insufficient query-related evidence."
    )

    assert result["retry_attempted"] is False

    # LLM should never be called when evidence is insufficient.
    mock_generate.assert_not_called()

    print("Insufficient query evidence test passed!")


def test_unsupported_citations_are_filtered():

    sources = [
        {
            "source_id": 1,
            "file_path": "backend/processing/cleaner.py",
            "element_name": "clean_repository_files",
            "content": "def clean_repository_files(files): return clean_content(files)",
            "start_line": 10,
            "end_line": 20,
        },
        {
            "source_id": 2,
            "file_path": "backend/github_app.py",
            "element_name": "fetch_repository_files",
            "content": "async def fetch_repository_files(): pass",
            "start_line": 30,
            "end_line": 40,
        },
    ]

    retrieval = {
        "context": "[SOURCE 1] cleaner.py\n[SOURCE 2] github_app.py",
        "sources": sources,
        "retrieved_chunks": 2,
    }

    validation = {
        "is_valid": True,
        "claims": [
            {
                "text": (
                    "clean_repository_files uses clean_content "
                    "to process repository files."
                ),
                "source_ids": [1, 2],
                "sources": sources,
            }
        ],
        "rejected_claims": [],
        "error": None,
    }

    evidence_result = {
        "supported": True,
        "supported_source_ids": [1],
        "unsupported_source_ids": [2],
        "reason": "Only cleaner.py supports this claim.",
        "verification_method": "llm_per_source_check",
        "verified_functions": ["clean_repository_files"],
    }

    with (
        patch(
            "backend.rag.rag_service.retrieve_context",
            return_value=retrieval,
        ),
        patch(
            "backend.rag.rag_service.has_query_evidence",
            return_value=True,
        ),
        patch(
            "backend.rag.rag_service.generate_response",
            new_callable=AsyncMock,
            return_value='{"claims": []}',
        ),
        patch(
            "backend.rag.rag_service.parse_and_validate_response",
            return_value=validation,
        ),
        patch(
            "backend.rag.rag_service.verify_claim_evidence",
            new_callable=AsyncMock,
            return_value=evidence_result,
        ),
    ):
        result = asyncio.run(
            answer_repository_question(
                query="How does clean_repository_files process files?",
                repository_id=4,
            )
        )

    # Only the supported citation should remain.
    assert len(result["claims"]) == 1
    assert result["claims"][0]["source_ids"] == [1]

    # The claim's source details must also be filtered.
    assert [
        source["source_id"]
        for source in result["claims"][0]["sources"]
    ] == [1]

    # The final response must not contain unsupported sources.
    assert [
        source["source_id"]
        for source in result["sources"]
    ] == [1]

    assert result["evidence_found"] is True

    print("Unsupported citation filtering test passed!")

def test_retry_succeeds_after_invalid_first_response():

    invalid_validation = {
        "is_valid": False,
        "claims": [],
        "rejected_claims": [],
        "error": "Invalid JSON response.",
    }

    valid_validation = {
        "is_valid": True,
        "claims": [
            {
                "text": "Repository indexing is performed by index_repository.",
                "source_ids": [1],
                "sources": SOURCES,
            }
        ],
        "rejected_claims": [],
        "error": None,
    }

    evidence_result = {
        "supported": True,
        "supported_source_ids": [1],
        "unsupported_source_ids": [],
        "reason": "The source code supports the claim.",
        "verification_method": "llm_per_source_check",
        "verified_functions": ["index_repository"],
    }

    with (
        patch(
            "backend.rag.rag_service.retrieve_context",
            return_value=RETRIEVAL,
        ),
        patch(
            "backend.rag.rag_service.has_query_evidence",
            return_value=True,
        ),
        patch(
            "backend.rag.rag_service.generate_response",
            new_callable=AsyncMock,
            side_effect=["invalid response", '{"claims": [...]}'],
        ) as mock_generate,
        patch(
            "backend.rag.rag_service.parse_and_validate_response",
            side_effect=[invalid_validation, valid_validation],
        ) as mock_parse,
        patch(
            "backend.rag.rag_service.verify_claim_evidence",
            new_callable=AsyncMock,
            return_value=evidence_result,
        ) as mock_verify,
    ):
        result = asyncio.run(
            answer_repository_question(
                query="How is repository indexing performed?",
                repository_id=4,
            )
        )

    assert result["retry_attempted"] is True
    assert result["evidence_found"] is True
    assert len(result["claims"]) == 1

    assert mock_generate.await_count == 2
    assert mock_parse.call_count == 2
    mock_verify.assert_awaited_once()

    print("Successful retry test passed!")

def test_retry_fails_after_two_invalid_responses():

    invalid_validation = {
        "is_valid": False,
        "claims": [],
        "rejected_claims": [],
        "error": "Invalid JSON response.",
    }

    with (
        patch(
            "backend.rag.rag_service.retrieve_context",
            return_value=RETRIEVAL,
        ),
        patch(
            "backend.rag.rag_service.has_query_evidence",
            return_value=True,
        ),
        patch(
            "backend.rag.rag_service.generate_response",
            new_callable=AsyncMock,
            side_effect=["invalid response", "still invalid"],
        ) as mock_generate,
        patch(
            "backend.rag.rag_service.parse_and_validate_response",
            side_effect=[
                invalid_validation,
                invalid_validation,
            ],
        ) as mock_parse,
        patch(
            "backend.rag.rag_service.verify_claim_evidence",
            new_callable=AsyncMock,
        ) as mock_verify,
    ):
        result = asyncio.run(
            answer_repository_question(
                query="How is repository indexing performed?",
                repository_id=4,
            )
        )

    assert result["retry_attempted"] is True
    assert result["evidence_found"] is False

    assert result["claims"] == []
    assert result["sources"] == []

    assert result["structured_validation"]["is_valid"] is False
    assert result["structured_validation"]["error"] == (
        "Invalid JSON response."
    )

    assert mock_generate.await_count == 2
    assert mock_parse.call_count == 2

    # Invalid responses must never reach evidence verification.
    mock_verify.assert_not_awaited()

    print("Unsuccessful retry test passed!")

def test_hybrid_search_boosts_keyword_only_results():
    semantic_results = [
        {
            "id": f"semantic_{i}",
            "content": f"Semantic chunk {i}",
            "metadata": {"element_name": f"semantic_{i}"},
            "distance": 0.5,
        }
        for i in range(1, 21)
    ]

    keyword_results = [
        {
            "id": f"keyword_{i}",
            "content": f"Keyword chunk {i}",
            "metadata": {"element_name": f"keyword_{i}"},
            "keyword_score": 10,
        }
        for i in range(1, 21)
    ]

    with (
        patch(
            "backend.rag.rag_service.search_chunks",
            return_value=semantic_results,
        ),
        patch(
            "backend.rag.rag_service.keyword_search_chunks",
            return_value=keyword_results,
        ),
    ):
        results = hybrid_search_chunks(
            query="generate embeddings",
            repository_id=4,
            n_results=10,
        )

    result_ids = [chunk["id"] for chunk in results]

    assert "keyword_8" in result_ids


def test_hybrid_search_combines_both_rankings():
    semantic_results = [
        {
            "id": "shared_chunk",
            "content": "Shared result",
            "metadata": {},
            "distance": 0.3,
        }
    ]

    keyword_results = [
        {
            "id": "shared_chunk",
            "content": "Shared result",
            "metadata": {},
            "keyword_score": 5,
        }
    ]

    with (
        patch(
            "backend.rag.rag_service.search_chunks",
            return_value=semantic_results,
        ),
        patch(
            "backend.rag.rag_service.keyword_search_chunks",
            return_value=keyword_results,
        ),
    ):
        results = hybrid_search_chunks(
            query="generate embeddings",
            repository_id=4,
            n_results=5,
        )

    assert len(results) == 1
    assert results[0]["rrf_score"] > 0
    assert results[0]["distance"] == 0.3

if __name__ == "__main__":
    test_retrieve_context()
    test_all_claims_supported()
    test_all_claims_rejected()
    test_mixed_claims()
    test_insufficient_query_evidence()

    print("RAG service tests passed!")