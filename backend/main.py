from backend.github_app import fetch_installation_repositories
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from backend.database import engine, Base, get_db
from backend import models, schemas
from backend.github_auth import router as github_router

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
