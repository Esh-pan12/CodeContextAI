# API Documentation

**Project:** CodeContext AI

## 1. Introduction

This document describes the FastAPI endpoints identified in the repository's backend application.

Endpoint methods, paths, handler names, parameters, response models and source references are extracted from the available backend source code.

## 2. API Summary

- **Total detected routes:** 14
- **Pydantic models detected:** 4

## 3. API Endpoint Details

### 3.1 `GET /`

- **HTTP Method:** GET
- **Endpoint:** `/`
- **Handler:** `home`
- **Source lines:** 41-42
- **Declared response model:** Not specified in the route decorator

#### Parameters

No handler parameters detected.

#### Explicit HTTP Error Statuses

No static HTTP error status codes detected.

### 3.2 `GET /repositories`

- **HTTP Method:** GET
- **Endpoint:** `/repositories`
- **Handler:** `get_repositories`
- **Source lines:** 47-51
- **Declared response model:** `list[schemas.RepositoryResponse]`

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

No static HTTP error status codes detected.

### 3.3 `POST /repositories`

- **HTTP Method:** POST
- **Endpoint:** `/repositories`
- **Handler:** `add_repository`
- **Source lines:** 56-67
- **Declared response model:** `schemas.RepositoryResponse`

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository` | `schemas.RepositoryCreate` | Request body | `No default specified` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Request Schema: `RepositoryCreate`

| Field | Type | Default / Requirement |
|---|---|---|
| `github_id` | `int` | `Required` |
| `name` | `str` | `Required` |
| `full_name` | `str` | `Required` |
| `owner` | `str` | `Required` |
| `github_url` | `str` | `Required` |
| `description` | `str | None` | `None` |
| `primary_language` | `str | None` | `None` |
| `is_private` | `bool` | `False` |
| `default_branch` | `str | None` | `None` |

#### Response Schema: `RepositoryResponse`

| Field | Type | Default / Requirement |
|---|---|---|

| `id` | `int` | `Required` |
| `github_id` | `int` | `Required` |
| `name` | `str` | `Required` |
| `full_name` | `str` | `Required` |
| `owner` | `str` | `Required` |
| `github_url` | `str` | `Required` |
| `description` | `str | None` | `None` |
| `primary_language` | `str | None` | `None` |
| `is_private` | `bool` | `Required` |
| `default_branch` | `str | None` | `None` |

#### Explicit HTTP Error Statuses

No static HTTP error status codes detected.

### 3.4 `POST /repositories/sync`

- **HTTP Method:** POST
- **Endpoint:** `/repositories/sync`
- **Handler:** `sync_repositories`
- **Source lines:** 318-361
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `500`

### 3.5 `DELETE /repositories/{repository_id}`

- **HTTP Method:** DELETE
- **Endpoint:** `/repositories/{repository_id}`
- **Handler:** `delete_repository`
- **Source lines:** 102-123
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `404`

### 3.6 `PUT /repositories/{repository_id}`

- **HTTP Method:** PUT
- **Endpoint:** `/repositories/{repository_id}`
- **Handler:** `update_repository`
- **Source lines:** 72-97
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `updated_data` | `schemas.RepositoryCreate` | Request body | `No default specified` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Request Schema: `RepositoryCreate`

| Field | Type | Default / Requirement |
|---|---|---|
| `github_id` | `int` | `Required` |
| `name` | `str` | `Required` |
| `full_name` | `str` | `Required` |
| `owner` | `str` | `Required` |
| `github_url` | `str` | `Required` |
| `description` | `str | None` | `None` |
| `primary_language` | `str | None` | `None` |
| `is_private` | `bool` | `False` |
| `default_branch` | `str | None` | `None` |

#### Explicit HTTP Error Statuses

- Static status code: `404`

### 3.7 `POST /repositories/{repository_id}/ask`

- **HTTP Method:** POST
- **Endpoint:** `/repositories/{repository_id}/ask`
- **Handler:** `ask_repository_question`
- **Source lines:** 520-549
- **Declared response model:** `schemas.AskResponse`

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `request` | `schemas.AskRequest` | Request body | `No default specified` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Request Schema: `AskRequest`

| Field | Type | Default / Requirement |
|---|---|---|
| `question` | `str` | `Field(min_length=1, max_length=2000, description='Question about the selected repository')` |

#### Response Schema: `AskResponse`

| Field | Type | Default / Requirement |
|---|---|---|

| `query` | `str` | `Required` |
| `repository_id` | `str` | `Required` |
| `answer` | `str` | `Required` |
| `claims` | `list[dict[str, Any]]` | `Required` |
| `sources` | `list[dict[str, Any]]` | `Required` |
| `retrieved_chunks` | `int` | `Required` |
| `structured_validation` | `dict[str, Any]` | `Required` |
| `retry_attempted` | `bool` | `Required` |
| `evidence_found` | `bool` | `Required` |

#### Explicit HTTP Error Statuses

- Static status code: `404`
- Static status code: `500`

### 3.8 `GET /repositories/{repository_id}/branches`

- **HTTP Method:** GET
- **Endpoint:** `/repositories/{repository_id}/branches`
- **Handler:** `get_repository_branches`
- **Source lines:** 365-401
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `404`
- Static status code: `502`
- Dynamic status code expression: `e.response.status_code`

### 3.9 `GET /repositories/{repository_id}/commits`

- **HTTP Method:** GET
- **Endpoint:** `/repositories/{repository_id}/commits`
- **Handler:** `get_repository_commits`
- **Source lines:** 405-444
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `branch` | `str | None` | Parameter (location inferred from signature) | `None` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `404`
- Static status code: `502`
- Dynamic status code expression: `e.response.status_code`

### 3.10 `GET /repositories/{repository_id}/file`

- **HTTP Method:** GET
- **Endpoint:** `/repositories/{repository_id}/file`
- **Handler:** `get_repository_file`
- **Source lines:** 174-219
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `path` | `str` | Parameter (location inferred from signature) | `No default specified` |
| `branch` | `str | None` | Parameter (location inferred from signature) | `None` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `400`
- Static status code: `404`
- Static status code: `502`
- Dynamic status code expression: `e.response.status_code`

### 3.11 `POST /repositories/{repository_id}/index`

- **HTTP Method:** POST
- **Endpoint:** `/repositories/{repository_id}/index`
- **Handler:** `index_github_repository`
- **Source lines:** 226-313
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `branch` | `str | None` | Parameter (location inferred from signature) | `None` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `400`
- Static status code: `404`
- Static status code: `422`
- Static status code: `502`

### 3.12 `GET /repositories/{repository_id}/issues`

- **HTTP Method:** GET
- **Endpoint:** `/repositories/{repository_id}/issues`
- **Handler:** `get_repository_issues`
- **Source lines:** 477-513
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `404`
- Static status code: `502`
- Dynamic status code expression: `e.response.status_code`

### 3.13 `GET /repositories/{repository_id}/pull-requests`

- **HTTP Method:** GET
- **Endpoint:** `/repositories/{repository_id}/pull-requests`
- **Handler:** `get_repository_pull_requests`
- **Source lines:** 447-474
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `404`
- Static status code: `500`

### 3.14 `GET /repositories/{repository_id}/tree`

- **HTTP Method:** GET
- **Endpoint:** `/repositories/{repository_id}/tree`
- **Handler:** `get_repository_tree`
- **Source lines:** 127-170
- **Declared response model:** Not specified in the route decorator

#### Parameters

| Name | Type | Location | Default |
|---|---|---|---|
| `repository_id` | `int` | Path parameter | `No default specified` |
| `branch` | `str | None` | Parameter (location inferred from signature) | `None` |
| `db` | `Session` | Dependency injection | `Depends(get_db)` |

#### Explicit HTTP Error Statuses

- Static status code: `400`
- Static status code: `404`
- Static status code: `502`

## 4. Available Request and Response Models

### AskRequest

| Field | Type | Default / Requirement |
|---|---|---|
| `question` | `str` | `Field(min_length=1, max_length=2000, description='Question about the selected repository')` |

### AskResponse

| Field | Type | Default / Requirement |
|---|---|---|
| `query` | `str` | `Required` |
| `repository_id` | `str` | `Required` |
| `answer` | `str` | `Required` |
| `claims` | `list[dict[str, Any]]` | `Required` |
| `sources` | `list[dict[str, Any]]` | `Required` |
| `retrieved_chunks` | `int` | `Required` |
| `structured_validation` | `dict[str, Any]` | `Required` |
| `retry_attempted` | `bool` | `Required` |
| `evidence_found` | `bool` | `Required` |

### RepositoryCreate

| Field | Type | Default / Requirement |
|---|---|---|
| `github_id` | `int` | `Required` |
| `name` | `str` | `Required` |
| `full_name` | `str` | `Required` |
| `owner` | `str` | `Required` |
| `github_url` | `str` | `Required` |
| `description` | `str | None` | `None` |
| `primary_language` | `str | None` | `None` |
| `is_private` | `bool` | `False` |
| `default_branch` | `str | None` | `None` |

### RepositoryResponse

| Field | Type | Default / Requirement |
|---|---|---|
| `id` | `int` | `Required` |
| `github_id` | `int` | `Required` |
| `name` | `str` | `Required` |
| `full_name` | `str` | `Required` |
| `owner` | `str` | `Required` |
| `github_url` | `str` | `Required` |
| `description` | `str | None` | `None` |
| `primary_language` | `str | None` | `None` |
| `is_private` | `bool` | `Required` |
| `default_branch` | `str | None` | `None` |

## 5. Documentation Scope and Limitations

- Endpoint paths and methods are extracted from FastAPI decorators.
- Handler parameters are extracted from Python function signatures.
- Pydantic fields are extracted from schemas.py.
- Explicit HTTPException status codes are listed where detected.
- This static analysis does not establish every possible runtime response or error condition.
- Authentication and authorization requirements are not assumed unless explicitly established by the source.
- Nested models, inherited fields, dynamically generated schemas and complex validation rules may require additional inspection.

---

*Generated by CodeContext AI from the available repository source.*