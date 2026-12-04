
from backend.rag.llm_client import generate_response
from backend.vector_store.chroma_store import get_repository_chunks
from backend.documentation.source_analyzer import analyze_repository


# Files that best represent the repository architecture.
PRIORITY_FILES = [
    "backend/main.py",
    "backend/models.py",
    "backend/schemas.py",
    "backend/github_app.py",
    "backend/github_auth.py",
    "backend/processing/pipeline.py",
    "backend/processing/indexer.py",
    "backend/processing/parser.py",
    "backend/processing/chunker.py",
    "backend/processing/cleaner.py",
    "backend/processing/embedder.py",
    "backend/processing/metadata.py",
    "backend/rag/rag_service.py",
    "backend/rag/context_builder.py",
    "backend/vector_store/chroma_store.py",
    "frontend/package.json",
    "frontend/src/app/layout.tsx",
    "frontend/src/app/page.tsx",
    "backend/documentation/source_analyzer.py",
    "backend/documentation/project_summary.py",
    "backend/documentation/module_documentation.py",
    "backend/documentation/api_documentation.py",
]





def build_project_context(
    repository_id: str | int,
    max_context_chars: int = 12000
) -> dict:
    """Build prioritized repository context for project documentation."""

    if repository_id is None:
        raise ValueError("Repository ID is required")

    if max_context_chars <= 0:
        raise ValueError("Context limit must be positive")

    chunks = get_repository_chunks(repository_id)

    if not chunks:
        raise ValueError("Repository has not been indexed yet")

    # Exclude test files.
    eligible_chunks = [
        chunk for chunk in chunks
        if not (
            "/test" in chunk["metadata"].get("file_path", "").lower()
            or chunk["metadata"].get("file_path", "").lower().startswith("test")
            or "/__tests__/" in chunk["metadata"].get("file_path", "").lower()
        )
    ]

    priority = {
        path: index
        for index, path in enumerate(PRIORITY_FILES)
    }

    # Group chunks by architectural file.
    files = {}

    for chunk in eligible_chunks:
        path = chunk["metadata"].get("file_path", "")

        if path not in priority:
            continue

        files.setdefault(path, []).append(chunk)

    if not files:
        raise ValueError("No representative source files found")

    # Sort chunks by their original source position.
    for path in files:
        files[path].sort(
            key=lambda chunk: chunk["metadata"].get("start_line", 0)
        )

    # Core files receive 75% of the context budget.
    core_files = {
        "backend/main.py",
        "backend/rag/rag_service.py",
        "backend/processing/pipeline.py",
        "backend/vector_store/chroma_store.py",
        "frontend/src/app/page.tsx",
        "backend/documentation/source_analyzer.py",
        "backend/documentation/project_summary.py",
        "backend/documentation/module_documentation.py",
        "backend/documentation/api_documentation.py",
    }

    core_paths = [
        path for path in PRIORITY_FILES
        if path in files and path in core_files
    ]

    supporting_paths = [
        path for path in PRIORITY_FILES
        if path in files and path not in core_files
    ]

    # Sample up to 12 chunks from core files
    # and up to 3 chunks from supporting files.
    for path in files:
        total = len(files[path])

        if path.startswith("backend/documentation/"):
            sample_limit = 6
        else:
            sample_limit = 12 if path in core_files else 3
        sample_count = min(total, sample_limit)

        if total > sample_count and sample_count > 1:
            indices = [
                round(i * (total - 1) / (sample_count - 1))
                for i in range(sample_count)
            ]
            files[path] = [
                files[path][index]
                for index in indices
            ]

    # Reserve separate context budgets.
    core_budget = int(max_context_chars * 0.75)
    supporting_budget = max_context_chars - core_budget

    context_parts = []
    included_files = []
    included_chunks = 0
    used_chars = 0

    def add_file_group(paths: list[str], group_budget: int) -> None:
        """Add chunks from a group using round-robin selection."""

        nonlocal used_chars, included_chunks

        group_start = used_chars

        max_chunks = max(
            (len(files[path]) for path in paths),
            default=0
        )

        for chunk_index in range(max_chunks):
            for path in paths:
                if chunk_index >= len(files[path]):
                    continue

                chunk = files[path][chunk_index]
                metadata = chunk["metadata"]

                header = (
                    f"\n[SOURCE: {path}]\n"
                    f"Language: {metadata.get('language', 'unknown')}\n"
                    f"Lines: {metadata.get('start_line', 0)}-"
                    f"{metadata.get('end_line', 0)}\n"
                )

                source = header + chunk["content"] + "\n"

                group_used = used_chars - group_start

                if group_used + len(source) > group_budget:
                    continue

                context_parts.append(source)
                used_chars += len(source)
                included_chunks += 1

                if path not in included_files:
                    included_files.append(path)

    # Prioritize core implementation.
    add_file_group(core_paths, core_budget)

    # Use the remaining reserved budget for supporting modules.
    add_file_group(supporting_paths, supporting_budget)

    if not context_parts:
        raise ValueError("No representative source code found")

    return {
        "repository_id": str(repository_id),
        "context": "\n".join(context_parts),
        "included_files": included_files,
        "included_chunks": included_chunks,
        "context_characters": used_chars,
    }



async def generate_project_summary(
    repository_id: str | int,
    repository_name: str,
    repository_description: str | None = None,
) -> dict:
    """Generate a Markdown project overview using indexed source code."""

    if not repository_name or not repository_name.strip():
        raise ValueError("Repository name is required")

    # Step 1: Build repository-wide context.
    context_data = build_project_context(repository_id)
    source_analysis = analyze_repository(repository_id)


    # Step 2.1: Build a structured source evidence summary.
    evidence_parts = []

    evidence_parts.append("VERIFIED SOURCE ANALYSIS")
    evidence_parts.append(
        f"Modules analyzed: "
        f"{source_analysis['statistics']['total_modules']}"
    )
    evidence_parts.append(
        f"Functions and classes extracted: "
        f"{source_analysis['statistics']['total_elements']}"
    )
    evidence_parts.append(
        f"API routes extracted: "
        f"{source_analysis['statistics']['total_api_routes']}"
    )

    evidence_parts.append("\nMODULES AND RESPONSIBILITIES EVIDENCE:")

    for module in source_analysis["modules"]:
        evidence_parts.append(
            f"\nFile: {module['file_path']}"
            f"\nIndexed chunks: {module['chunk_count']}"
            f"\nExtracted elements: {module['element_count']}"
        )

    evidence_parts.append("\nEXTRACTED FUNCTIONS AND CLASSES:")

    for element in source_analysis["elements"]:
        evidence_parts.append(
            f"- {element['element_type']}: "
            f"{element['element_name']} "
            f"({element['file_path']}, "
            f"lines {element['start_line']}-{element['end_line']})"
        )

    evidence_parts.append("\nVERIFIED FASTAPI ROUTES:")

    for route in source_analysis["api_routes"]:
        evidence_parts.append(
            f"- {route['method']} {route['path']} "
            f"-> {route['function_name']} "
            f"(lines {route['start_line']}-{route['end_line']})"
        )

    documentation_paths = {
        "backend/documentation/source_analyzer.py",
        "backend/documentation/project_summary.py",
        "backend/documentation/module_documentation.py",
        "backend/documentation/api_documentation.py",
    }
    analyzed_documentation_modules = [
        module["file_path"]
        for module in source_analysis["modules"]
        if module["file_path"] in documentation_paths
    ]
    evidence_parts.append("\\nDOCUMENTATION GENERATION SOURCE EVIDENCE:")
    if analyzed_documentation_modules:
        evidence_parts.extend(
            f"- Analyzed implementation file: {path}"
            for path in analyzed_documentation_modules
        )
    else:
        evidence_parts.append(
            "Documentation generator source files were not present "
            "in the indexed repository snapshot."
        )

    source_evidence = "\n".join(evidence_parts)


    # Step 2: Prepare verified project information.
    project_info = f"""
Project name: {repository_name}

Project description: {repository_description or "Not provided"}

Verified technology information:

Backend:
- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- ChromaDB
- Sentence Transformers
- Embedding model: sentence-transformers/all-MiniLM-L6-v2
- Embedding dimension: 384

AI generation:
- Ollama
- Model: qwen2.5-coder:3b

Frontend:
- Next.js 16.4.6
- React 19.3.0
- TypeScript
- Tailwind CSS 4.3.3
- React Syntax Highlighter

These technologies are verified from the existing project
configuration and implementation.
"""

    # Step 3: Define strict documentation instructions.
    system_prompt = """
You are a strict source-code documentation generator.

Your only responsibility is to document facts established by
the supplied repository context and verified project metadata.

MANDATORY RULES:

1. Never invent technologies, features, endpoints, integrations,
   deployment methods, workflows or architecture.
2. Do not use general software engineering assumptions.
3. A filename or module name alone is not proof that a feature
   is implemented.
4. Do not claim Docker, Kubernetes, CI/CD, cloud deployment,
   scalability, search UI, code editor or session management
   unless explicitly demonstrated in the supplied evidence.
5. Do not invent future enhancements or project roadmaps.
6. Use only the supplied verified technology stack.
7. If a requested detail cannot be verified, write:
   "Not established by the available source code."
8. Do not describe planned functionality as implemented.
9. Do not add sections outside the requested structure.
10. The repository information is an indexed snapshot and may
    not represent the latest source version.

ACCURACY IS MORE IMPORTANT THAN COMPLETENESS.

Return Markdown only.
"""


    # Step 4: Construct the generation prompt.
    prompt = f"""
Create detailed, factual technical documentation for this repository.

PROJECT METADATA:
{project_info}

DOCUMENTATION REQUIREMENTS:

Write for a software developer who wants to understand how this
project is actually implemented.

Use concrete implementation details from the source context.
Explain what the code does, how components interact, and how data
flows through the system.

Do not produce generic descriptions of technologies or frameworks.

Use EXACTLY this structure:

# Project Overview

## 1. Introduction
- Explain what CodeContext AI does.
- Identify the problem it addresses.
- Explain its main purpose and value to developers.
- Base every statement on implementation evidence.

## 2. Technology Stack
Organize technologies into:
- Frontend
- Backend
- Database and Vector Storage
- AI and Embeddings

For each technology, briefly explain its actual role in this project.
Use only verified project metadata and source evidence.

## 3. System Architecture
Explain the actual architecture in terms of:
- Frontend responsibilities.
- Backend responsibilities.
- PostgreSQL responsibilities.
- ChromaDB responsibilities.
- Embedding generation and storage.
- Ollama and LLM response generation.

Explain interactions between these components only when
demonstrated by the source code.

## 4. Core Components
Explain the responsibilities of actual implemented modules.
Also document the Phase 5 documentation-generation components when their source is present in the supplied evidence:
- source_analyzer.py: analyzes indexed modules and code elements and extracts FastAPI routes from backend/main.py.
- project_summary.py: builds prioritized repository context and uses the language model to generate a Project Overview.
- module_documentation.py: deterministically generates a module inventory from source analysis, including paths, languages, chunk counts, extracted elements, line references and API routes.
- api_documentation.py: uses Python AST to extract FastAPI route handlers, parameters, declared response models, explicit HTTPException statuses and Pydantic fields from schemas.py.
Do not claim that the module or API generators use LLM-generated behavioral explanations.

Prioritize these components when supported by the source:
- GitHub authentication and repository integration.
- Repository synchronization and source file exploration.
- Code cleaning and filtering.
- Tree-sitter parsing.
- Structure-aware code chunking.
- Metadata extraction.
- Embedding generation.
- ChromaDB storage and retrieval.
- Hybrid search and context construction.
- RAG-based question answering.
- Frontend repository exploration and Q&A interface.

For each component, explain its actual responsibility, key input/output
or interaction, and place in the overall system when source evidence
supports it. Avoid repeating the architecture section.

## 5. Implemented Features
Describe concrete implemented capabilities, separating:
- User-facing frontend functionality.
- Backend API functionality.
- Internal processing and AI functionality.
- Documentation-generation functionality.

Include automated generation of Project Overview, Module Documentation and API Documentation in Markdown. Distinguish the LLM-based Project Overview from the deterministic source-analysis-based Module and API generators.

Include GitHub integration, repository synchronization, repository file exploration with syntax highlighting, branches, commits, pull requests, issues, code processing, hybrid retrieval, AI-powered repository Q&A, and source citations only when supported by the supplied evidence.

IMPORTANT:
- A backend API route does not prove that the same operation is exposed as a user-facing frontend feature.
- Describe repository create/update/delete only as backend API capabilities if the routes establish them; do not describe them as frontend features unless the frontend source demonstrates that.
- Do not claim automatic indexing on repository addition unless the source demonstrates that exact trigger.
- Do not omit major implemented features merely because they are not part of the AI workflow.
- Do not claim a feature merely because a related module exists.

## 6. Project Workflow
Explain the actual workflows separately and in sequence.

A. GitHub and repository exploration:
GitHub App authentication, repository synchronization, retrieval
of repository metadata and source files, and frontend exploration.
Mention branches, commits, pull requests and issues where supported.

B. Code indexing:
Source-file filtering and cleaning, Tree-sitter parsing,
structure-aware chunking, metadata extraction, embedding generation,
and ChromaDB storage. Explain the roles of PostgreSQL and ChromaDB
separately and do not say PostgreSQL stores vector embeddings.

C. Repository question answering:
User question, hybrid semantic and keyword retrieval, context
construction (including neighboring chunks when supported),
LLM response generation through Ollama, evidence validation,
and source citation display.

D. Documentation generation:
Repository source analysis, module and code-element extraction,
FastAPI route and Pydantic schema extraction, followed by generation
of Project Overview, Module Documentation and API Documentation.
Explain the different generation methods accurately.

Include only stages demonstrated by the supplied code.
Do not imply that question answering automatically re-indexes
the repository or that indexing is automatic on repository addition
unless the source explicitly demonstrates that trigger.

ACCURACY RULES:
- Never invent endpoints, features, integrations, or workflows.
- Distinguish semantic and keyword retrieval from LLM generation.
- PostgreSQL stores relational application/repository data.
- ChromaDB stores and retrieves code chunks and their embeddings;
  do not describe it as the relational database.
- Do not say PostgreSQL stores vector embeddings.
- Distinguish backend API routes from frontend user-facing features.
- Do not claim automatic indexing unless the exact trigger is shown.
- Do not claim Docker, Kubernetes, CI/CD, or cloud deployment.
- Do not present backend CRUD routes as frontend capabilities.
- Do not describe planned functionality as implemented.
- Avoid repeating the same explanation in multiple sections.
- If a detail cannot be established, say:
  "Not established by the available source code."
- The indexed source context is a snapshot and may not represent
  the latest source version.
- Module Documentation is a deterministic structural inventory; do not claim it explains function behavior unless the source explicitly supports that explanation.
- API Documentation is based on static AST extraction and does not establish every runtime response, error condition or authentication requirement.
- Prefer accurate, specific explanations over broad claims.

VERIFIED STRUCTURAL SOURCE ANALYSIS:

{source_evidence}

REPOSITORY SOURCE CONTEXT:

{context_data["context"]}
"""



    # Step 5: Generate documentation using Ollama.
    summary = await generate_response(
        prompt=prompt,
        system_prompt=system_prompt,
        temperature=0.1,
        num_predict=2600,
    )

    # Step 6: Validate the generated Markdown structure.
    import re

    required_headings = [
        "1. Introduction",
        "2. Technology Stack",
        "3. System Architecture",
        "4. Core Components",
        "5. Implemented Features",
        "6. Project Workflow",
    ]

    def validate_summary(content: str) -> bool:
        actual_headings = re.findall(
            r"^## (.+)$",
            content,
            flags=re.MULTILINE
        )

        has_title = bool(re.search(
            r"^# Project Overview\s*$",
            content,
            flags=re.MULTILINE
        ))

        return has_title and actual_headings == required_headings

    # Step 7: Retry once if the structure is incorrect.
    if not validate_summary(summary):
        correction_prompt = f"""
Your previous response did not follow the required structure.

Regenerate the complete Project Overview using ONLY the
repository evidence supplied below.

You MUST use exactly these headings in this exact order:

# Project Overview
## 1. Introduction
## 2. Technology Stack
## 3. System Architecture
## 4. Core Components
## 5. Implemented Features
## 6. Project Workflow

Do not add any other headings.
Do not add testing, deployment, future enhancements,
or conclusion sections.

Do not invent features or integrations.
Explain only what is established by the source code.

PROJECT METADATA:
{project_info}

VERIFIED STRUCTURAL SOURCE ANALYSIS:
{source_evidence}

REPOSITORY SOURCE CONTEXT:
{context_data["context"]}
"""

        summary = await generate_response(
            prompt=correction_prompt,
            system_prompt=system_prompt,
            temperature=0.1,
            num_predict=2600,
        )

    # Step 8: Final validation.
    if not validate_summary(summary):
        actual_headings = re.findall(
            r"^## (.+)$",
            summary,
            flags=re.MULTILINE
        )

        has_title = bool(re.search(
            r"^# Project Overview\s*$",
            summary,
            flags=re.MULTILINE
        ))

        print("TITLE VALID:", has_title)
        print("HEADINGS VALID:", actual_headings == required_headings)
        print("EXPECTED:", repr(required_headings))
        print("ACTUAL:", repr(actual_headings))

        raise RuntimeError(
            "Documentation generation failed after one retry."
        )

    return {
        "repository_id": str(repository_id),
        "repository_name": repository_name,
        "document_type": "project_summary",
        "content": summary,
        "included_files": context_data["included_files"],
        "included_chunks": context_data["included_chunks"],
    }