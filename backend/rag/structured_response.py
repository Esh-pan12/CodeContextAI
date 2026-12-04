import re
import ast
import json
from backend.rag.evidence_extractor import verify_direct_call_claim
from backend.rag.llm_client import generate_response

def has_explicit_transaction_evidence(sources: list[dict]) -> bool:
    """
    Check whether source code explicitly demonstrates
    a transaction boundary.
    """

    code = "\n".join(
        source.get("content", "")
        for source in sources
        if isinstance(source.get("content"), str)
    )

    # Explicit transaction context managers.
    context_manager_patterns = [
        r"\bwith\s+[\w.]+\.(?:begin|begin_nested)\s*\(",
        r"\bwith\s+[\w.]*transaction\.atomic\s*\(",
        r"@[\w.]*transactional\b",
    ]

    if any(
        re.search(pattern, code)
        for pattern in context_manager_patterns
    ):
        return True

    # Explicit manual transaction lifecycle.
    has_begin = re.search(
        r"\b[\w.]*begin\s*\(",
        code
    )

    has_commit = re.search(
        r"\b[\w.]*commit\s*\(",
        code
    )

    has_rollback = re.search(
        r"\b[\w.]*rollback\s*\(",
        code
    )

    return bool(has_begin and has_commit and has_rollback)

def has_disabled_progress_bar_evidence(
    claim_text: str,
    content: str,
) -> bool:
    """
    Verify claims that explicitly state progress bars are disabled.
    """

    if not re.search(r"\bprogress bars?\b", claim_text, re.IGNORECASE):
        return False

    if not re.search(
        r"\b(disabled|not displayed|not shown|does not show|doesn't show|does not include|doesn't include|no progress bars?)\b",
        claim_text,
        re.IGNORECASE,
    ):
        return False

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return False

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                if (
                    keyword.arg == "show_progress_bar"
                    and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value is False
                ):
                    return True

    return False

def parse_and_validate_response(
    response: str,
    sources: list[dict],
) -> dict:
    """
    Parse the LLM's structured JSON response and validate
    every claim against the retrieved source metadata.
    """

    if not isinstance(response, str) or not response.strip():
        raise ValueError("Response cannot be empty")

    if not isinstance(sources, list):
        raise ValueError("Sources must be a list")

    # Build a lookup of source IDs and their metadata.
    source_lookup = {
        source["source_id"]: source
        for source in sources
        if isinstance(source, dict)
        and isinstance(source.get("source_id"), int)
        and not isinstance(source.get("source_id"), bool)
    }

    # Parse the JSON returned by the LLM.
    cleaned_response = response.strip()

    # Remove Markdown code fences if the model adds them.
    if cleaned_response.startswith("```"):
        lines = cleaned_response.splitlines()

        if lines[-1].strip() == "```":
            lines = lines[1:-1]
        else:
            lines = lines[1:]

        cleaned_response = "\n".join(lines).strip()

    try:
        data = json.loads(cleaned_response)
    except json.JSONDecodeError as exc:
        return {
        "is_valid": False,
        "claims": [],
        "rejected_claims": [],
        "error": f"Invalid JSON response: {exc}",
        }

    if not isinstance(data, dict):
        return {
            "is_valid": False,
            "claims": [],
            "rejected_claims": [],
            "error": "Response must be a JSON object",
        }

    raw_claims = data.get("claims")

    if not isinstance(raw_claims, list):
        return {
            "is_valid": False,
            "claims": [],
            "rejected_claims": [],
            "error": "Response must contain a claims array",
        }

    validated_claims = []
    rejected_claims = []

    # Validate each claim independently.
    for index, claim in enumerate(raw_claims):

        if not isinstance(claim, dict):
            rejected_claims.append({
                "claim_index": index,
                "reason": "Claim must be a JSON object",
            })
            continue

        text = claim.get("text")
        source_ids = claim.get("source_ids")

        if not isinstance(text, str) or not text.strip():
            rejected_claims.append({
                "claim_index": index,
                "reason": "Claim text is missing or invalid",
            })
            continue

        if not isinstance(source_ids, list) or not source_ids:
            rejected_claims.append({
                "claim_index": index,
                "reason": "Claim has no source IDs",
            })
            continue

        # Source IDs must be integers, not booleans.
        if any(
            not isinstance(source_id, int)
            or isinstance(source_id, bool)
            for source_id in source_ids
        ):
            rejected_claims.append({
                "claim_index": index,
                "reason": "Source IDs must be integers",
            })
            continue

        # Remove duplicate IDs while preserving order.
        source_ids = list(dict.fromkeys(source_ids))

        invalid_ids = [
            source_id
            for source_id in source_ids
            if source_id not in source_lookup
        ]

        if invalid_ids:
            rejected_claims.append({
                "claim_index": index,
                "text": text,
                "reason": "Unknown source IDs",
                "invalid_source_ids": invalid_ids,
            })
            continue

        # Map source IDs to actual file and line metadata.
        claim_sources = [
            source_lookup[source_id]
            for source_id in source_ids
        ]

        validated_claims.append({
            "text": text.strip(),
            "source_ids": source_ids,
            "sources": claim_sources,
        })

    is_valid = (
        len(validated_claims) > 0
        and len(rejected_claims) == 0
    )

    return {
        "is_valid": is_valid,
        "claims": validated_claims,
        "rejected_claims": rejected_claims,
        "error": None,
    }

def group_function_sources(sources: list[dict]) -> list[dict]:
    """
    Combine chunks from the same function while removing
    only byte-verified overlapping content.
    """

    groups = {}

    for source in sources:
        key = (
            source.get("file_path"),
            source.get("element_name"),
        )

        if not key[0] or not key[1]:
            key = (
                source.get("file_path"),
                f"__source_{source['source_id']}",
            )

        if key not in groups:
            groups[key] = {
                "source_ids": [],
                "file_path": source.get("file_path"),
                "element_name": source.get("element_name"),
                "start_line": source.get("start_line", 0),
                "content_parts": [],
            }

        groups[key]["source_ids"].append(source["source_id"])
        groups[key]["content_parts"].append(source)

    grouped_sources = []

    for group in groups.values():
        ordered_sources = sorted(
            group["content_parts"],
            key=lambda source: (
                source.get("start_byte")
                if isinstance(source.get("start_byte"), int)
                else float("inf"),
                source.get("start_line", 0),
            ),
        )

        combined_parts = []
        segment_bytes = None
        segment_start = None
        segment_end = None

        for source in ordered_sources:
            content = source.get("content", "")
            if not content:
                continue

            content_bytes = content.encode("utf-8")

            start = source.get("start_byte")
            end = source.get("end_byte")

            valid_offsets = (
                isinstance(start, int)
                and not isinstance(start, bool)
                and isinstance(end, int)
                and not isinstance(end, bool)
                and start >= 0
                and end > start
                and len(content_bytes) == end - start
            )

            if not combined_parts:
                combined_parts.append(content)
                if valid_offsets:
                    segment_bytes = content_bytes
                    segment_start = start
                    segment_end = end
                continue

            if (
                valid_offsets
                and segment_bytes is not None
                and segment_start <= start < segment_end
            ):
                overlap_length = min(segment_end, end) - start
                offset = start - segment_start

                expected = segment_bytes[
                    offset:offset + overlap_length
                ]
                actual = content_bytes[:overlap_length]

                if expected == actual:
                    remaining = content_bytes[overlap_length:]

                    if remaining:
                        combined_parts.append(
                            remaining.decode("utf-8")
                        )
                        segment_bytes += remaining

                    segment_end = max(segment_end, end)
                    continue

            # No verified overlap: preserve the complete chunk.
            combined_parts.append("\n" + content)

            if valid_offsets:
                segment_bytes = content_bytes
                segment_start = start
                segment_end = end
            else:
                segment_bytes = None
                segment_start = None
                segment_end = None

        group["content"] = "".join(combined_parts)
        grouped_sources.append(group)

    return grouped_sources


async def verify_claim_evidence(claim: dict) -> dict:
    """
    Verify claims against grouped source chunks.
    Related chunks from the same function are evaluated together.
    """

    claim_text = claim["text"]
    sources = claim["sources"]

    supported_source_ids = []
    unsupported_source_ids = []
    verified_functions = []
    verification_reasons = []
    verification_methods = set()

    # Step 1: Check transaction claims before LLM verification.
    transaction_claim = re.search(
        r"\b(transaction|transactions|transactional|atomic|atomicity)\b",
        claim_text,
        re.IGNORECASE
    )

    if (
        transaction_claim
        and not has_explicit_transaction_evidence(sources)
    ):
        return {
            "supported": False,
            "supported_source_ids": [],
            "unsupported_source_ids": [
                source["source_id"] for source in sources
            ],
            "reason": (
                "The cited code does not demonstrate an explicit "
                "transaction boundary or rollback mechanism."
            ),
            "verification_method": "python_static_check",
            "verified_functions": [],
        }

    # Step 2: Group related source chunks.
    grouped_sources = group_function_sources(sources)

    # Step 3: Verify each complete function group.
    for group in grouped_sources:

        source_ids = group["source_ids"]
        file_path = group["file_path"]
        element_name = group["element_name"]
        content = group["content"]

        if element_name and element_name in claim_text:
            if element_name not in verified_functions:
                verified_functions.append(element_name)

        # Step 3A: Check directly observable function calls.
        direct_call = verify_direct_call_claim(
            claim_text=claim_text,
            content=content,
            file_path=file_path,
        )

        if direct_call:
            supported_source_ids.extend(source_ids)

            verification_reasons.append(
                f"Sources {source_ids}: Direct function call "
                f"'{direct_call['name']}' verified."
            )

            verification_methods.add("deterministic")
            continue

        # Step 3B: Check explicitly disabled progress bars.
        if has_disabled_progress_bar_evidence(
            claim_text,
            content,
        ):
            supported_source_ids.extend(source_ids)

            verification_reasons.append(
                f"Sources {source_ids}: Explicit "
                "show_progress_bar=False argument verified."
            )

            verification_methods.add("deterministic")
            continue

        # Step 3C: Verify the combined code using the LLM.
        prompt = f"""
You are a strict software code evidence evaluator.

Determine whether the supplied code supports the claim.

Claim:
{claim_text}

File:
{file_path}

Function:
{element_name}

Important:
The supplied code may contain multiple adjacent chunks
of the same function, combined in source-line order.

Treat these chunks as one continuous function implementation.
Do not reject a function merely because its implementation
was originally split across multiple retrieved chunks.

Rules:
1. Check what the code actually does.
2. Evaluate the complete supplied function code together.
3. Function calls can delegate work to other functions.
4. Do not invent the internal implementation of called functions.
5. Prefer executable code over docstrings.
6. Do not assume behavior that is not demonstrated.
7. Return supported=true only if the combined code supports the claim.

Combined source code:
{content}

Return ONLY valid JSON:

{{
    "supported": true,
    "reason": "Brief explanation"
}}
"""

        verification_methods.add("llm_grouped_source_check")

        try:
            response = await generate_response(
                prompt=prompt,
                system_prompt=(
                    "You are a strict software code evidence evaluator. "
                    "Evaluate the complete supplied function code. "
                    "Return valid JSON."
                ),
                temperature=0.0,
                num_predict=200,
            )

            result = json.loads(response)

            if (
                not isinstance(result, dict)
                or not isinstance(result.get("supported"), bool)
            ):
                raise ValueError("Invalid evidence evaluation format")

            if result["supported"]:
                supported_source_ids.extend(source_ids)
            else:
                unsupported_source_ids.extend(source_ids)

            verification_reasons.append(
                f"Sources {source_ids}: {result.get('reason', '')}"
            )

        except (json.JSONDecodeError, ValueError):
            unsupported_source_ids.extend(source_ids)

            verification_reasons.append(
                f"Sources {source_ids}: Invalid evidence evaluation response."
            )

    # Step 4: Remove duplicate source IDs.
    supported_source_ids = list(dict.fromkeys(supported_source_ids))
    unsupported_source_ids = list(dict.fromkeys(unsupported_source_ids))

    return {
        "supported": len(supported_source_ids) > 0,
        "supported_source_ids": supported_source_ids,
        "unsupported_source_ids": [
            source_id
            for source_id in unsupported_source_ids
            if source_id not in supported_source_ids
        ],
        "reason": " ".join(verification_reasons),
        "verification_method": (
            "mixed"
            if len(verification_methods) > 1
            else next(iter(verification_methods), "none")
        ),
        "verified_functions": verified_functions,
    }
