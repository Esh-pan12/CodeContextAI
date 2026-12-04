# Module Documentation

**Project:** CodeContext AI

## 1. Introduction

This document provides a source-based inventory of the modules identified in the indexed repository.

It includes module paths, programming languages, indexed chunk counts, extracted functions and classes, source line references, and detected API routes.

## 2. Repository Analysis Summary

- **Total modules:** 32
- **Total extracted elements:** 97
- **Total API routes:** 14

## 3. Module Details

### 3.1 `README.md`

- **Language:** Unknown
- **Indexed chunks:** 1
- **Extracted functions/classes:** 0

#### Extracted Functions and Classes

No functions or classes were extracted from the indexed source for this module.

### 3.2 `backend/database.py`

- **Language:** Python
- **Indexed chunks:** 1
- **Extracted functions/classes:** 1

#### Extracted Functions and Classes

- **Function:** `get_db` (Lines 21-26)

### 3.3 `backend/documentation/project_summary.py`

- **Language:** Python
- **Indexed chunks:** 11
- **Extracted functions/classes:** 2

#### Extracted Functions and Classes

- **Function:** `build_project_context` (Lines 29-159)
- **Function:** `generate_project_summary` (Lines 162-303)

### 3.4 `backend/github_app.py`

- **Language:** Python
- **Indexed chunks:** 21
- **Extracted functions/classes:** 10

#### Extracted Functions and Classes

- **Function:** `generate_app_jwt` (Lines 20-54)
- **Function:** `generate_installation_token` (Lines 57-97)
- **Function:** `fetch_installation_repositories` (Lines 100-138)
- **Function:** `fetch_repository_tree` (Lines 141-180)
- **Function:** `fetch_repository_file` (Lines 182-231)
- **Function:** `fetch_repository_files` (Lines 234-287)
- **Function:** `fetch_repository_branches` (Lines 290-318)
- **Function:** `fetch_repository_commits` (Lines 322-359)
- **Function:** `fetch_repository_pull_requests` (Lines 363-403)
- **Function:** `fetch_repository_issues` (Lines 407-450)

### 3.5 `backend/github_auth.py`

- **Language:** Python
- **Indexed chunks:** 8
- **Extracted functions/classes:** 3

#### Extracted Functions and Classes

- **Function:** `github_login` (Lines 33-75)
- **Function:** `github_callback` (Lines 79-176)
- **Function:** `github_me` (Lines 180-215)

### 3.6 `backend/main.py`

- **Language:** Python
- **Indexed chunks:** 20
- **Extracted functions/classes:** 14

#### Extracted Functions and Classes

- **Function:** `home` (Lines 41-42)
- **Function:** `get_repositories` (Lines 47-51)
- **Function:** `add_repository` (Lines 56-67)
- **Function:** `update_repository` (Lines 72-97)
- **Function:** `delete_repository` (Lines 102-123)
- **Function:** `get_repository_tree` (Lines 127-170)
- **Function:** `get_repository_file` (Lines 174-219)
- **Function:** `index_github_repository` (Lines 226-313)
- **Function:** `sync_repositories` (Lines 318-361)
- **Function:** `get_repository_branches` (Lines 365-401)
- **Function:** `get_repository_commits` (Lines 405-444)
- **Function:** `get_repository_pull_requests` (Lines 447-474)
- **Function:** `get_repository_issues` (Lines 477-513)
- **Function:** `ask_repository_question` (Lines 520-549)

#### API Routes

- **GET /** — `home` (Lines 41-42)
- **GET /repositories** — `get_repositories` (Lines 47-51)
- **POST /repositories** — `add_repository` (Lines 56-67)
- **PUT /repositories/{repository_id}** — `update_repository` (Lines 72-97)
- **DELETE /repositories/{repository_id}** — `delete_repository` (Lines 102-123)
- **GET /repositories/{repository_id}/tree** — `get_repository_tree` (Lines 127-170)
- **GET /repositories/{repository_id}/file** — `get_repository_file` (Lines 174-219)
- **POST /repositories/{repository_id}/index** — `index_github_repository` (Lines 226-313)
- **POST /repositories/sync** — `sync_repositories` (Lines 318-361)
- **GET /repositories/{repository_id}/branches** — `get_repository_branches` (Lines 365-401)
- **GET /repositories/{repository_id}/commits** — `get_repository_commits` (Lines 405-444)
- **GET /repositories/{repository_id}/pull-requests** — `get_repository_pull_requests` (Lines 447-474)
- **GET /repositories/{repository_id}/issues** — `get_repository_issues` (Lines 477-513)
- **POST /repositories/{repository_id}/ask** — `ask_repository_question` (Lines 520-549)

### 3.7 `backend/models.py`

- **Language:** Python
- **Indexed chunks:** 2
- **Extracted functions/classes:** 1

#### Extracted Functions and Classes

- **Class:** `Repository` (Lines 15-50)

### 3.8 `backend/processing/chunker.py`

- **Language:** Python
- **Indexed chunks:** 10
- **Extracted functions/classes:** 4

#### Extracted Functions and Classes

- **Function:** `get_tokenizer` (Lines 16-26)
- **Function:** `count_tokens` (Lines 29-43)
- **Function:** `split_oversized_element` (Lines 46-164)
- **Function:** `chunk_file` (Lines 167-218)

### 3.9 `backend/processing/cleaner.py`

- **Language:** Python
- **Indexed chunks:** 3
- **Extracted functions/classes:** 3

#### Extracted Functions and Classes

- **Function:** `should_process_file` (Lines 47-68)
- **Function:** `clean_content` (Lines 71-89)
- **Function:** `clean_repository_files` (Lines 92-118)

### 3.10 `backend/processing/embedder.py`

- **Language:** Python
- **Indexed chunks:** 3
- **Extracted functions/classes:** 3

#### Extracted Functions and Classes

- **Function:** `get_embedding_model` (Lines 11-17)
- **Function:** `generate_embedding` (Lines 20-35)
- **Function:** `generate_embeddings` (Lines 38-57)

### 3.11 `backend/processing/indexer.py`

- **Language:** Python
- **Indexed chunks:** 1
- **Extracted functions/classes:** 1

#### Extracted Functions and Classes

- **Function:** `index_repository` (Lines 5-28)

### 3.12 `backend/processing/metadata.py`

- **Language:** Python
- **Indexed chunks:** 2
- **Extracted functions/classes:** 1

#### Extracted Functions and Classes

- **Function:** `extract_metadata` (Lines 4-27)

### 3.13 `backend/processing/parser.py`

- **Language:** Python
- **Indexed chunks:** 5
- **Extracted functions/classes:** 4

#### Extracted Functions and Classes

- **Function:** `get_node_name` (Lines 42-51)
- **Function:** `parse_code` (Lines 54-96)
- **Function:** `traverse` (Lines 67-89)
- **Function:** `parse_file` (Lines 99-118)

### 3.14 `backend/processing/pipeline.py`

- **Language:** Python
- **Indexed chunks:** 2
- **Extracted functions/classes:** 1

#### Extracted Functions and Classes

- **Function:** `process_repository` (Lines 8-62)

### 3.15 `backend/rag/citation_validator.py`

- **Language:** Python
- **Indexed chunks:** 2
- **Extracted functions/classes:** 1

#### Extracted Functions and Classes

- **Function:** `validate_source_citations` (Lines 4-55)

### 3.16 `backend/rag/context_builder.py`

- **Language:** Python
- **Indexed chunks:** 8
- **Extracted functions/classes:** 2

#### Extracted Functions and Classes

- **Function:** `_remove_verified_overlap` (Lines 1-96)
- **Function:** `build_context` (Lines 99-181)

### 3.17 `backend/rag/evidence_extractor.py`

- **Language:** Python
- **Indexed chunks:** 10
- **Extracted functions/classes:** 4

#### Extracted Functions and Classes

- **Function:** `get_node_text` (Lines 23-28)
- **Function:** `extract_evidence` (Lines 31-126)
- **Function:** `traverse` (Lines 72-122)
- **Function:** `verify_direct_call_claim` (Lines 129-177)

### 3.18 `backend/rag/llm_client.py`

- **Language:** Python
- **Indexed chunks:** 3
- **Extracted functions/classes:** 1

#### Extracted Functions and Classes

- **Function:** `generate_response` (Lines 8-69)

### 3.19 `backend/rag/prompt_builder.py`

- **Language:** Python
- **Indexed chunks:** 4
- **Extracted functions/classes:** 2

#### Extracted Functions and Classes

- **Function:** `build_prompt` (Lines 30-61)
- **Function:** `build_structured_prompt` (Lines 107-164)

### 3.20 `backend/rag/rag_service.py`

- **Language:** Python
- **Indexed chunks:** 24
- **Extracted functions/classes:** 5

#### Extracted Functions and Classes

- **Function:** `hybrid_search_chunks` (Lines 20-171)
- **Function:** `retrieve_context` (Lines 174-243)
- **Function:** `has_query_evidence` (Lines 246-282)
- **Function:** `extract_terms` (Lines 266-275)
- **Function:** `answer_repository_question` (Lines 285-565)

### 3.21 `backend/rag/structured_response.py`

- **Language:** Python
- **Indexed chunks:** 23
- **Extracted functions/classes:** 5

#### Extracted Functions and Classes

- **Function:** `has_explicit_transaction_evidence` (Lines 7-48)
- **Function:** `has_disabled_progress_bar_evidence` (Lines 50-83)
- **Function:** `parse_and_validate_response` (Lines 85-233)
- **Function:** `group_function_sources` (Lines 235-353)
- **Function:** `verify_claim_evidence` (Lines 356-544)

### 3.22 `backend/schemas.py`

- **Language:** Python
- **Indexed chunks:** 6
- **Extracted functions/classes:** 6

#### Extracted Functions and Classes

- **Class:** `RepositoryCreate` (Lines 5-14)
- **Class:** `RepositoryResponse` (Lines 17-30)
- **Class:** `Config` (Lines 29-30)
- **Class:** `AskRequest` (Lines 32-47)
- **Function:** `validate_question` (Lines 41-47)
- **Class:** `AskResponse` (Lines 50-59)

### 3.23 `backend/vector_store/chroma_store.py`

- **Language:** Python
- **Indexed chunks:** 24
- **Extracted functions/classes:** 11

#### Extracted Functions and Classes

- **Function:** `get_chroma_client` (Lines 22-29)
- **Function:** `get_collection` (Lines 32-42)
- **Function:** `generate_chunk_id` (Lines 45-54)
- **Function:** `add_chunks` (Lines 57-137)
- **Function:** `delete_repository` (Lines 140-147)
- **Function:** `get_neighboring_chunks` (Lines 149-219)
- **Function:** `replace_repository_chunks` (Lines 221-263)
- **Function:** `search_chunks` (Lines 265-311)
- **Function:** `keyword_search_chunks` (Lines 315-438)
- **Function:** `extract_terms` (Lines 357-381)
- **Function:** `get_repository_chunks` (Lines 441-475)

### 3.24 `frontend/AGENTS.md`

- **Language:** Unknown
- **Indexed chunks:** 1
- **Extracted functions/classes:** 0

#### Extracted Functions and Classes

No functions or classes were extracted from the indexed source for this module.

### 3.25 `frontend/README.md`

- **Language:** Unknown
- **Indexed chunks:** 3
- **Extracted functions/classes:** 0

#### Extracted Functions and Classes

No functions or classes were extracted from the indexed source for this module.

### 3.26 `frontend/next-env.d.ts`

- **Language:** TypeScript
- **Indexed chunks:** 1
- **Extracted functions/classes:** 0

#### Extracted Functions and Classes

No functions or classes were extracted from the indexed source for this module.

### 3.27 `frontend/next.config.ts`

- **Language:** TypeScript
- **Indexed chunks:** 1
- **Extracted functions/classes:** 0

#### Extracted Functions and Classes

No functions or classes were extracted from the indexed source for this module.

### 3.28 `frontend/package.json`

- **Language:** Unknown
- **Indexed chunks:** 2
- **Extracted functions/classes:** 0

#### Extracted Functions and Classes

No functions or classes were extracted from the indexed source for this module.

### 3.29 `frontend/src/app/globals.css`

- **Language:** Unknown
- **Indexed chunks:** 1
- **Extracted functions/classes:** 0

#### Extracted Functions and Classes

No functions or classes were extracted from the indexed source for this module.

### 3.30 `frontend/src/app/layout.tsx`

- **Language:** TypeScript (TSX)
- **Indexed chunks:** 1
- **Extracted functions/classes:** 1

#### Extracted Functions and Classes

- **Function:** `RootLayout` (Lines 20-29)

### 3.31 `frontend/src/app/page.tsx`

- **Language:** TypeScript (TSX)
- **Indexed chunks:** 82
- **Extracted functions/classes:** 11

#### Extracted Functions and Classes

- **Function:** `getLanguage` (Lines 91-111)
- **Function:** `Home` (Lines 115-1370)
- **Function:** `handleAskQuestion` (Lines 177-216)
- **Function:** `fetchRepositories` (Lines 219-239)
- **Function:** `handleSync` (Lines 242-270)
- **Function:** `handleIndexRepository` (Lines 273-310)
- **Function:** `handleOpenRepository` (Lines 312-443)
- **Function:** `handleBranchChange` (Lines 446-505)
- **Function:** `handleOpenFile` (Lines 509-541)
- **Function:** `toggleFolder` (Lines 543-549)
- **Function:** `renderTree` (Lines 555-606)

### 3.32 `frontend/tsconfig.json`

- **Language:** Unknown
- **Indexed chunks:** 2
- **Extracted functions/classes:** 0

#### Extracted Functions and Classes

No functions or classes were extracted from the indexed source for this module.

## 4. Documentation Scope and Limitations

- Module information is derived from indexed repository source.
- Function and class names are extracted from parsed code.
- Line references correspond to the indexed source metadata.
- API routes are extracted from the FastAPI application source.
- This document does not claim that a module implements functionality solely because of its filename.
- Detailed behavioral descriptions are not inferred when the available structural analysis cannot establish them.

---

*Generated by CodeContext AI from the indexed repository snapshot.*