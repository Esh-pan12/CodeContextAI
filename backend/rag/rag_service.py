import re
from backend.vector_store.chroma_store import (
    search_chunks,
    keyword_search_chunks,
    get_neighboring_chunks,
)
from backend.rag.context_builder import build_context
from backend.rag.llm_client import generate_response

from backend.rag.prompt_builder import (
    STRUCTURED_SYSTEM_PROMPT,
    build_structured_prompt,
)

from backend.rag.structured_response import (
    parse_and_validate_response,
    verify_claim_evidence,
)

def hybrid_search_chunks(
    query: str,
    repository_id: str | int,
    n_results: int = 5,
    rrf_k: int = 60,
    keyword_weight: float = 2.0
) -> list[dict]:
    """
    Combine semantic and keyword search using
    Reciprocal Rank Fusion (RRF).
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    if repository_id is None:
        raise ValueError("Repository ID is required")

    if n_results <= 0:
        raise ValueError("n_results must be positive")

    if rrf_k <= 0:
        raise ValueError("rrf_k must be positive")

    if keyword_weight <= 0:
        raise ValueError("keyword_weight must be positive")

    # Retrieve more candidates than the final result count.
    candidate_count = max(n_results * 2, 10)

    # Step 1: Semantic search
    semantic_results = search_chunks(
        query=query,
        n_results=candidate_count,
        repository_id=repository_id
    )

    # Step 2: Keyword search
    keyword_results = keyword_search_chunks(
        query=query,
        n_results=candidate_count,
        repository_id=repository_id
    )

        # Step 3: Combine rankings using weighted RRF.
    combined_results = {}

    ranked_lists = [
        (semantic_results, 1.0),
        (keyword_results, keyword_weight),
    ]

    for results, weight in ranked_lists:

        for rank, result in enumerate(results, start=1):

            chunk_id = result["id"]

            if chunk_id not in combined_results:
                combined_results[chunk_id] = {
                    **result,
                    "rrf_score": 0.0
                }

            combined_results[chunk_id]["rrf_score"] += (
                weight / (rrf_k + rank)
            )

            # Preserve metadata from both retrieval methods.
            combined_results[chunk_id].update({
                key: value
                for key, value in result.items()
                if key not in ("rrf_score", "distance")
            })

    # Step 4: Rank by combined RRF score.
    ranked_results = sorted(
        combined_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    # Identify chunks retrieved by semantic search.
    semantic_ids = {
        result["id"]
        for result in semantic_results
    }

    # Identify keyword-only candidates.
    keyword_only_results = [
        combined_results[result["id"]]
        for result in keyword_results
        if result["id"] not in semantic_ids
    ]

    selected_results = ranked_results[:n_results]

    # Reserve up to two positions for keyword-only candidates.
    keyword_quota = min(
        max(1, (n_results + 3) // 4),
        n_results,
        len(keyword_only_results)
    )

    selected_ids = {
        result["id"]
        for result in selected_results
    }

    selected_keyword_only = sum(
        1
        for result in selected_results
        if result["id"] not in semantic_ids
    )

    for candidate in keyword_only_results:

        if selected_keyword_only >= keyword_quota:
            break

        if candidate["id"] in selected_ids:
            continue

        # Find the lowest-ranked semantic result to replace.
        replacement_index = next(
            (
                index
                for index in range(len(selected_results) - 1, -1, -1)
                if selected_results[index]["id"] in semantic_ids
            ),
            None
        )

        if replacement_index is None:
            break

        replaced = selected_results[replacement_index]

        selected_results[replacement_index] = candidate

        selected_ids.remove(replaced["id"])
        selected_ids.add(candidate["id"])

        selected_keyword_only += 1

    # Keep results ordered by their RRF scores.
    selected_results.sort(
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return selected_results


def retrieve_context(
    query: str,
    repository_id: str | int,
    n_results: int = 5,
    max_context_chars: int = 12000
) -> dict:
    """
    Retrieve relevant code using hybrid search
    and construct context for the LLM.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    if n_results <= 0:
        raise ValueError("n_results must be positive")

    if repository_id is None:
        raise ValueError("Repository ID is required")


    # Step 1: Retrieve using hybrid search.
    chunks = hybrid_search_chunks(
    query=query,
    repository_id=repository_id,
    n_results=n_results
    )


    # Step 2: Expand retrieved chunks with their neighbours.
    expanded_chunks = {}

    # Preserve the original search results and their scores.
    retrieved_chunks_by_id = {
        chunk["id"]: chunk
        for chunk in chunks
    }

    for chunk in chunks:
        neighboring_chunks = get_neighboring_chunks(
            chunk=chunk,
            repository_id=repository_id,
            window=1
        )

        for neighboring_chunk in neighboring_chunks:
            chunk_id = neighboring_chunk["id"]

            if chunk_id in retrieved_chunks_by_id:
                # Keep original semantic distance and RRF score.
                expanded_chunks[chunk_id] = retrieved_chunks_by_id[chunk_id]
            else:
                # Additional neighbours have no independent search score.
                expanded_chunks.setdefault(chunk_id, neighboring_chunk)

# Step 3: Construct context.
    result = build_context(
        chunks=list(expanded_chunks.values()),
        max_context_chars=max_context_chars
    )



    return {
        "query": query,
        "repository_id": str(repository_id),
        "retrieved_chunks": len(result["sources"]),
        "context": result["context"],
        "sources": result["sources"]
    }


def has_query_evidence(query: str, context: str) -> bool:
    """
    Check whether retrieved context contains meaningful
    terms from the user's query.

    This is a conservative first-pass evidence gate,
    not a semantic proof of factual support.
    """

    stop_words = {
        "which", "what", "where", "when", "who", "why", "how",
        "is", "are", "was", "were", "the", "a", "an",
        "to", "for", "of", "in", "on", "at", "by", "with",
        "and", "or", "but", "this", "that", "these", "those",
        "function", "method", "class", "file", "code",
        "does", "do", "did", "can", "could", "would",
        "integrates", "integrate", "using", "used",
        "send", "api", "performed", "repository"
    }

    def extract_terms(text: str) -> set[str]:
        # Split snake_case, camelCase and ordinary words.
        text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9]*", text.lower())

        return {
            token
            for token in tokens
            if len(token) > 1 and token not in stop_words
        }

    query_terms = extract_terms(query)
    context_terms = extract_terms(context)

    matched_terms = query_terms & context_terms

    return bool(matched_terms)


async def answer_repository_question(
    query: str,
    repository_id: str | int,
    n_results: int = 5,
    max_context_chars: int = 12000,
) -> dict:
    """
    Answer repository questions using hybrid retrieval,
    structured LLM generation and source ID validation.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    if repository_id is None:
        raise ValueError("Repository ID is required")

    # Step 1: Retrieve repository context.
    retrieval = retrieve_context(
        query=query,
        repository_id=repository_id,
        n_results=n_results,
        max_context_chars=max_context_chars,
    )

    # Step 2: Handle missing context.
    if not retrieval["context"].strip():
        return {
            "query": query,
            "repository_id": str(repository_id),
            "answer": "No relevant repository context was found.",
            "claims": [],
            "sources": [],
            "retrieved_chunks": 0,
            "structured_validation": {
                "is_valid": False,
                "claims": [],
                "rejected_claims": [],
                "error": "No repository context found.",
            },
            "retry_attempted": False,
            "evidence_found": False,
        }

    # Step 2.5: Check whether retrieved context
    # contains meaningful evidence for the query.
    evidence_found = has_query_evidence(
        query=query,
        context=retrieval["context"],
    )

    if not evidence_found:
        return {
            "query": query,
            "repository_id": str(repository_id),
            "answer": (
                "I couldn't find sufficient evidence in this "
                "repository to answer that question."
            ),
            "claims": [],
            "sources": [],
            "retrieved_chunks": retrieval["retrieved_chunks"],
            "structured_validation": {
                "is_valid": False,
                "claims": [],
                "rejected_claims": [],
                "error": "Insufficient query-related evidence.",
            },
            "retry_attempted": False,
            "evidence_found": False,
        }
    # Step 3: Build structured prompt.
    prompt = build_structured_prompt(
        query=query,
        context=retrieval["context"],
    )

    # Step 4: Generate structured response.
    raw_response = await generate_response(
        prompt=prompt,
        system_prompt=STRUCTURED_SYSTEM_PROMPT,
        temperature=0.1,
        num_predict=1024,
    )
    print("\nINITIAL RAW RESPONSE:")
    print(repr(raw_response))

    # Step 5: Parse and validate the response.
    validation = parse_and_validate_response(
        response=raw_response,
        sources=retrieval["sources"],
    )

    retry_attempted = False

    # Step 6: Retry once if structured validation fails.
    if not validation["is_valid"]:

        retry_attempted = True

        retry_prompt = f"""
Your previous response did not pass structured validation.

Generate a corrected JSON response.

Follow this exact structure:

{{
    "claims": [
        {{
            "text": "A factual repository statement.",
            "source_ids": [1]
        }}
    ]
}}

Requirements:
1. Return valid JSON only.
2. Every claim must have at least one source ID.
3. Use only source IDs from the repository context.
4. Never invent source IDs.
5. If you cannot support a claim, omit it.
6. If no claims can be supported, return an empty claims array.

Repository context:

{retrieval["context"]}

Question:

{query}

Previous response:

{raw_response}
"""

        raw_response = await generate_response(
            prompt=retry_prompt,
            system_prompt=STRUCTURED_SYSTEM_PROMPT,
            temperature=0.1,
            num_predict=1024,
        )
        print("\nRETRY RAW RESPONSE:")
        print(repr(raw_response))

        # Validate the regenerated response.
        validation = parse_and_validate_response(
            response=raw_response,
            sources=retrieval["sources"],
        )
    # Step 6.5: Handle responses that remain invalid after retry.
    if not validation["is_valid"]:
        return {
            "query": query,
            "repository_id": str(repository_id),
            "answer": (
                "I couldn't generate a valid structured answer "
                "from the repository context. Please try again."
            ),
            "claims": [],
            "sources": [],
            "retrieved_chunks": retrieval["retrieved_chunks"],
            "structured_validation": validation,
            "retry_attempted": retry_attempted,
            "evidence_found": False,
        }
    # Step 6.9: Expand claims with related chunks from the same function.
    all_sources = retrieval["sources"]

    for claim in validation["claims"]:
        expanded_sources = {}

        for cited_source in claim["sources"]:
            file_path = cited_source.get("file_path")
            element_name = cited_source.get("element_name")

            for source in all_sources:
                if (
                    source.get("file_path") == file_path
                    and source.get("element_name") == element_name
                    and element_name is not None
                ):
                    expanded_sources[source["source_id"]] = source

        claim["sources"] = sorted(
            expanded_sources.values(),
            key=lambda source: source.get("start_line", 0),
        )

        claim["source_ids"] = [
            source["source_id"]
            for source in claim["sources"]
        ]
    # Step 7: Verify whether each claim is supported by its cited code.
    supported_claims = []
    evidence_rejected_claims = []

    for index, claim in enumerate(validation["claims"]):
        evidence_result = await verify_claim_evidence(claim)

        supported_ids = evidence_result.get(
            "supported_source_ids", []
        )

        if evidence_result["supported"] and supported_ids:

            # Keep only independently verified citations.
            claim["sources"] = [
                source
                for source in claim["sources"]
                if source["source_id"] in supported_ids
            ]

            claim["source_ids"] = [
                source["source_id"]
                for source in claim["sources"]
            ]

            claim["evidence_check"] = evidence_result
            supported_claims.append(claim)

        else:
            evidence_rejected_claims.append({
                "claim": claim["text"],
                "source_ids": claim["source_ids"],
                "reason": evidence_result["reason"],
                "verification_method": evidence_result[
                    "verification_method"
                ],
            })

    # Keep only evidence-supported claims.
    validation["claims"] = supported_claims

    # Record evidence rejections separately.
    validation["rejected_claims"].extend(
        evidence_rejected_claims
    )

    # Update the overall validation status.
    validation["is_valid"] = (
        len(supported_claims) > 0
        and len(validation["rejected_claims"]) == 0
    )

    # Final evidence status: at least one claim passed verification.
    evidence_found = len(supported_claims) > 0


    # Step 8: Collect only sources used by supported claims.
    used_sources = {}

    for claim in supported_claims:
        for source in claim["sources"]:
            source_id = source["source_id"]
            used_sources[source_id] = source

    # Step 9: Construct the final answer.
    answer = "\n\n".join(
        claim["text"] for claim in supported_claims
    )

    if not answer:
        answer = (
            "I couldn't verify a sufficiently supported answer "
            "from the repository's source code."
        )

    # Step 10: Return the final RAG response.
    return {
        "query": query,
        "repository_id": str(repository_id),
        "answer": answer,
        "claims": supported_claims,
        "sources": list(used_sources.values()),
        "retrieved_chunks": retrieval["retrieved_chunks"],
        "structured_validation": validation,
        "retry_attempted": retry_attempted,
        "evidence_found": evidence_found,
    }
