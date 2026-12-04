from typing import Any
from pydantic import BaseModel, Field, field_validator


class RepositoryCreate(BaseModel):
    github_id: int
    name: str
    full_name: str
    owner: str
    github_url: str
    description: str | None = None
    primary_language: str | None = None
    is_private: bool = False
    default_branch: str | None = None


class RepositoryResponse(BaseModel):
    id: int
    github_id: int
    name: str
    full_name: str
    owner: str
    github_url: str
    description: str | None = None
    primary_language: str | None = None
    is_private: bool
    default_branch: str | None = None

    class Config:
        from_attributes = True

class AskRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
        description="Question about the selected repository"
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Question cannot be empty")

        return value


class AskResponse(BaseModel):
    query: str
    repository_id: str
    answer: str
    claims: list[dict[str, Any]]
    sources: list[dict[str, Any]]
    retrieved_chunks: int
    structured_validation: dict[str, Any]
    retry_attempted: bool
    evidence_found: bool
