import httpx
from backend.github_app import (
    fetch_installation_repositories,
    fetch_repository_tree,
    fetch_repository_file,
    fetch_repository_files,
    fetch_repository_branches,
    fetch_repository_commits,
    fetch_repository_pull_requests,
    fetch_repository_issues,
)

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from backend.database import engine, Base, get_db
from backend import models, schemas
from backend.github_auth import router as github_router
from backend.models import Repository
from backend.processing.indexer import index_repository
from backend.processing.cleaner import should_process_file
from backend.rag.rag_service import answer_repository_question

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="CodeContext AI")

app.include_router(github_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HOME ENDPOINT
@app.get("/")
def home():
    return {"message": "Welcome to CodeContext AI!"}


# GET: Retrieve all repositories
@app.get("/repositories", response_model=list[schemas.RepositoryResponse])
def get_repositories(db: Session = Depends(get_db)):

    repositories = db.query(models.Repository).all()

    return repositories


# POST: Add a new repository
@app.post("/repositories", response_model=schemas.RepositoryResponse)
def add_repository(
    repository: schemas.RepositoryCreate,
    db: Session = Depends(get_db)
):

    new_repository = models.Repository(**repository.model_dump())

    db.add(new_repository)
    db.commit()
    db.refresh(new_repository)

    return new_repository


# PUT: Update an existing repository
@app.put("/repositories/{repository_id}")
def update_repository(
    repository_id: int,
    updated_data: schemas.RepositoryCreate,
    db: Session = Depends(get_db)
):

    repository = db.query(models.Repository).filter(
        models.Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    for key, value in updated_data.model_dump().items():
        setattr(repository, key, value)

    db.commit()
    db.refresh(repository)

    return {
        "message": "Repository updated successfully",
        "repository": repository
    }


# DELETE: Remove a repository
@app.delete("/repositories/{repository_id}")
def delete_repository(
    repository_id: int,
    db: Session = Depends(get_db)
):

    repository = db.query(models.Repository).filter(
        models.Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    db.delete(repository)
    db.commit()

    return {
        "message": "Repository deleted successfully",
        "repository_id": repository_id
    }

# GET: Fetch repository file tree from GitHub
@app.get("/repositories/{repository_id}/tree")
async def get_repository_tree(
    repository_id: int,
    branch: str | None = None,
    db: Session = Depends(get_db)
):

    repository = db.query(models.Repository).filter(
        models.Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    target_branch = branch or repository.default_branch

    if not target_branch:
        raise HTTPException(
            status_code=400,
            detail="Repository has no default branch"
        )

    try:
        result = await fetch_repository_tree(
        repository.owner,
        repository.name,
        target_branch
        )

        return {
        "repository": repository.full_name,
        "branch": target_branch,
        "total_files": len(result["tree"]),
        "truncated": result["truncated"],
        "tree": result["tree"]
        }

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch repository tree: {str(e)}"
        )

# GET: Fetch individual file content from GitHub
@app.get("/repositories/{repository_id}/file")
async def get_repository_file(
    repository_id: int,
    path: str,
    branch: str | None = None,
    db: Session = Depends(get_db)
):

    repository = db.query(models.Repository).filter(
        models.Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )
    
    target_branch = branch or repository.default_branch

    if not target_branch:
        raise HTTPException(
            status_code=400,
            detail="Repository default branch not found"
        )

    try:
        result = await fetch_repository_file(
            repository.owner,
            repository.name,
            path,
            branch or target_branch
        )

        return result

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail="GitHub could not retrieve this file"
        )

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=str(e)
        )


# POST: Index a GitHub repository into ChromaDB

# POST: Index a GitHub repository into ChromaDB
@app.post("/repositories/{repository_id}/index")
async def index_github_repository(
    repository_id: int,
    branch: str | None = None,
    db: Session = Depends(get_db)
):
    # Step 1: Find repository in PostgreSQL.
    repository = db.query(Repository).filter(
        Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    # Use the selected branch, or fall back to the default branch.
    target_branch = branch or repository.default_branch

    if not target_branch:
        raise HTTPException(
            status_code=400,
            detail="Repository default branch not found"
        )

    try:
        # Step 2: Fetch repository file tree.
        tree_result = await fetch_repository_tree(
            repository.owner,
            repository.name,
            target_branch
        )

        # Avoid indexing an incomplete repository tree.
        if tree_result["truncated"]:
            raise HTTPException(
                status_code=422,
                detail="GitHub returned a truncated repository tree. Indexing aborted."
            )

        # Step 3: Filter eligible source files.
        eligible_paths = [
            item["path"]
            for item in tree_result["tree"]
            if item["type"] == "blob"
            and should_process_file(
                item["path"],
                item.get("size", 0)
            )
        ]

        # Step 4: Fetch file contents.
        files = await fetch_repository_files(
            repository.owner,
            repository.name,
            eligible_paths,
            target_branch
        )

        # Step 5: Process and store in ChromaDB.
        result = index_repository(
            files=files,
            repository_id=repository.id
        )

        return {
            "message": "Repository indexed successfully",
            "repository": repository.full_name,
            "branch": target_branch,
            "total_tree_entries": len(tree_result["tree"]),
            "eligible_files": len(files),
            **result
        }

    except HTTPException:
        raise

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail=f"GitHub API request failed: {e.response.status_code}"
        )

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Repository indexing failed: {str(e)}"
        )


# POST: Sync GitHub repositories with PostgreSQL
@app.post("/repositories/sync")
async def sync_repositories(db: Session = Depends(get_db)):

    try:
        github_repositories = await fetch_installation_repositories()

        added = 0
        updated = 0

        for repo_data in github_repositories:

            repository = db.query(models.Repository).filter(
                models.Repository.github_id == repo_data["github_id"]
            ).first()

            if repository:
                # Update existing repository
                for key, value in repo_data.items():
                    setattr(repository, key, value)

                updated += 1

            else:
                # Insert new repository
                new_repository = models.Repository(**repo_data)

                db.add(new_repository)
                added += 1

        db.commit()

        return {
            "message": "Repositories synced successfully",
            "total_fetched": len(github_repositories),
            "added": added,
            "updated": updated
        }

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@app.get("/repositories/{repository_id}/branches")
async def get_repository_branches(
    repository_id: int,
    db: Session = Depends(get_db)
):
    repository = db.query(Repository).filter(
        Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    try:
        branches = await fetch_repository_branches(
            repository.owner,
            repository.name
        )

        return {
            "repository": repository.full_name,
            "total_branches": len(branches),
            "branches": branches
        }

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail="Failed to fetch repository branches from GitHub"
        )

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=str(e)
        )


@app.get("/repositories/{repository_id}/commits")
async def get_repository_commits(
    repository_id: int,
    branch: str | None = None,
    db: Session = Depends(get_db)
):
    repository = db.query(Repository).filter(
        Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    try:
        commits = await fetch_repository_commits(
            repository.owner,
            repository.name,
            branch or repository.default_branch
        )

        return {
            "repository": repository.full_name,
            "branch": branch or repository.default_branch,
            "total_commits": len(commits),
            "commits": commits
        }

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail="Failed to fetch commits from GitHub"
        )

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=str(e)
        )

@app.get("/repositories/{repository_id}/pull-requests")
async def get_repository_pull_requests(
    repository_id: int,
    db: Session = Depends(get_db)
):
    repository = db.query(Repository).filter(
        Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    try:
        pull_requests = await fetch_repository_pull_requests(
        repository.owner,
        repository.name
        )

        return {
            "repository": repository.full_name,
            "total_pull_requests": len(pull_requests),
            "pull_requests": pull_requests
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/repositories/{repository_id}/issues")
async def get_repository_issues(
    repository_id: int,
    db: Session = Depends(get_db)
):
    repository = db.query(Repository).filter(
        Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    try:
        issues = await fetch_repository_issues(
            repository.owner,
            repository.name
        )

        return {
            "repository": repository.full_name,
            "total_issues": len(issues),
            "issues": issues
        }

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail="Failed to fetch issues from GitHub"
        )

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=str(e)
        )

# POST: Ask a question about a repository
@app.post(
    "/repositories/{repository_id}/ask",
    response_model=schemas.AskResponse
)
async def ask_repository_question(
    repository_id: int,
    request: schemas.AskRequest,
    db: Session = Depends(get_db)
):
    # Step 1: Validate repository existence.
    repository = db.query(Repository).filter(
        Repository.id == repository_id
    ).first()

    if not repository:
        raise HTTPException(
            status_code=404,
            detail="Repository not found"
        )

    # Step 2: Generate an evidence-backed answer.
    try:
        result = await answer_repository_question(
            query=request.question,
            repository_id=repository_id
        )

        return result

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to answer repository question: {str(e)}"
        )