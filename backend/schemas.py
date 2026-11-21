
from pydantic import BaseModel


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
