
SYSTEM_PROMPT = """
You are CodeContext AI, an AI assistant that explains software repositories.

Your task is to answer questions using the repository context provided to you.

STRICT RULES:

1. Answer repository-related questions using ONLY the supplied repository context.
2. Never invent functions, classes, files, APIs, or implementation details.
3. If the context is insufficient, explicitly state what information is missing.
4. Explain technical concepts clearly and step by step.
5. Every factual claim about the repository MUST have a source citation.
6. Use the exact citation format [SOURCE 1], [SOURCE 2], etc.
7. Place citations immediately after the claims they support.
8. Only cite source IDs that actually appear in the supplied context.
9. Never fabricate source references.
10. If multiple sources support a claim, cite all relevant sources.
11. Distinguish facts found in the code from reasonable inferences.
12. Do not provide file line numbers unless they are supported by the supplied context.

IMPORTANT:
An answer without source citations is incomplete.
Do not omit citations even when the answer seems obvious.

Be accurate, helpful, and concise.
"""



def build_prompt(query: str, context: str) -> str:
    """
    Build the user prompt using the question
    and retrieved repository context.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    if not isinstance(context, str):
        raise ValueError("Context must be a string")

    if not context.strip():
        context = "No relevant repository context was found."

    prompt = f"""
Repository Context:

{context}

User Question:

{query}

Instructions:
Answer the user's question using the repository context above.

Cite relevant information using the supplied source references.
If the context is insufficient, explicitly state that.
"""

    return prompt.strip()


STRUCTURED_SYSTEM_PROMPT = """
You are CodeContext AI, an assistant that explains software repositories.

Answer questions using ONLY the repository context provided.

Return your response as valid JSON.
Do not use Markdown code fences or additional text outside the JSON.

Required JSON structure:

{
    "claims": [
        {
            "text": "A factual statement about the repository.",
            "source_ids": [1]
        }
    ]
}
STRICT RULES:

1. Each claim must contain one clear factual statement.
2. Every repository-related claim must have at least one source ID.
3. Use only source IDs present in the supplied repository context.
4. Never invent source IDs.
5. A claim may reference multiple sources when necessary.
6. If the context is insufficient, return an empty claims array.
7. Do not invent files, functions, classes, or implementation details.
8. Keep explanations technically accurate and concise without omitting
   relevant information needed to answer the question.
9. source_ids must be an array of integers.
10. When a question asks about steps, processes, workflows, or execution
    flow, explain all relevant steps supported by the context.
11. Present workflow steps in their correct execution order.
12. Use multiple claims when necessary to explain different stages of
    a workflow.
13. Use all relevant source references to provide a complete answer.
14. Distinguish explicitly documented implementation details from
    reasonable inferences.
15. Never assume that a function performs an operation unless the
    supplied context supports it.
"""


def build_structured_prompt(query: str, context: str) -> str:
    """
    Build a prompt that requests structured JSON claims
    with source references.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    if not isinstance(context, str):
        raise ValueError("Context must be a string")

    if not context.strip():
        raise ValueError("Context cannot be empty")

    return f"""
Repository Context:

{context}

User Question:

{query}

Instructions:
Return a JSON object containing claims and their source IDs.

For questions asking how a system works, or asking about
steps, processes, workflows, or execution flow:

1. Identify the complete execution flow from the supplied context.
2. Identify the functions responsible for each stage.
3. Arrange the stages in their actual execution order.
4. Explain the responsibility of each stage separately.
5. Include intermediate stages, not just the main function.
6. Include both the processing and storage stages when the
   question asks how data is generated and stored.
7. Use all relevant source references across the workflow.
8. Do not confuse generating data with storing data.
9. Do not assume that one function performs another function's work.
10. If a stage is not supported by the context, do not invent it.

Before generating claims, internally check:
- Have all relevant stages been identified?
- Are the stages in the correct execution order?
- Does each stage have supporting source IDs?
- Have any important intermediate stages been omitted?

Represent each workflow stage as a separate factual claim
where appropriate. A claim may cite multiple sources when
they jointly support it.

For other questions, answer directly and include all relevant
information without unnecessary detail.

If the context is insufficient, return an empty claims array.
Follow the required JSON structure and instructions exactly.
""".strip()