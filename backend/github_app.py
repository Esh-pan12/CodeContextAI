import base64
import os
import httpx
import time
from pathlib import Path

import jwt
from dotenv import load_dotenv

load_dotenv()

# GitHub App configuration
GITHUB_APP_ID = os.getenv("GITHUB_APP_ID")
PRIVATE_KEY_PATH = os.getenv("GITHUB_PRIVATE_KEY_PATH")

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def generate_app_jwt():

    if not GITHUB_APP_ID:
        raise ValueError("GITHUB_APP_ID is missing from .env")

    if not PRIVATE_KEY_PATH:
        raise ValueError("GITHUB_PRIVATE_KEY_PATH is missing from .env")

    # Locate the private key
    key_path = PROJECT_ROOT / PRIVATE_KEY_PATH

    if not key_path.exists():
        raise FileNotFoundError("GitHub private key not found")

    # Read the private key
    with open(key_path, "r", encoding="utf-8") as key_file:
        private_key = key_file.read()

    # JWT payload
    now = int(time.time())

    payload = {
        "iat": now - 60,
        "exp": now + (9 * 60),
        "iss": GITHUB_APP_ID
    }

    # Generate JWT
    token = jwt.encode(
        payload,
        private_key,
        algorithm="RS256"
    )

    return token


async def generate_installation_token():

    installation_id = os.getenv("GITHUB_INSTALLATION_ID")

    if not installation_id:
        raise ValueError("GITHUB_INSTALLATION_ID is missing")

    # Generate JWT for GitHub App authentication
    app_jwt = generate_app_jwt()

    url = (
        f"https://api.github.com/app/installations/"
        f"{installation_id}/access_tokens"
    )

    headers = {
        "Authorization": f"Bearer {app_jwt}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    async with httpx.AsyncClient(timeout=30) as client:

        response = await client.post(
            url,
            headers=headers
        )

    if response.status_code != 201:
        raise Exception(
            f"Installation token generation failed: "
            f"{response.status_code} - {response.text}"
        )

    token_data = response.json()

    return {
        "access_token": token_data["token"],
        "expires_at": token_data["expires_at"],
        "permissions": token_data.get("permissions", {})
    }


async def fetch_installation_repositories():

    installation_data = await generate_installation_token()

    access_token = installation_data["access_token"]

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    async with httpx.AsyncClient(timeout=30) as client:

        response = await client.get(
            "https://api.github.com/installation/repositories",
            headers=headers
        )

        response.raise_for_status()

        data = response.json()

    repositories = data["repositories"]

    return [
        {
            "github_id": repo["id"],
            "name": repo["name"],
            "full_name": repo["full_name"],
            "owner": repo["owner"]["login"],
            "github_url": repo["html_url"],
            "description": repo["description"],
            "primary_language": repo["language"],
            "is_private": repo["private"],
            "default_branch": repo["default_branch"]
        }
        for repo in repositories
    ]


async def fetch_repository_tree(owner: str, repo: str, branch: str):

    installation_data = await generate_installation_token()

    access_token = installation_data["access_token"]

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}/git/trees/{branch}?recursive=1"
    )

    async with httpx.AsyncClient(timeout=30) as client:

        response = await client.get(
            url,
            headers=headers
        )

        response.raise_for_status()

        data = response.json()

    return {
        "tree": [
            {
                "path": item["path"],
                "type": item["type"],
                "size": item.get("size", 0),
                "sha": item["sha"]
            }
            for item in data["tree"]
        ],
        "truncated": data["truncated"]
    }

async def fetch_repository_file(
    owner: str,
    repo: str,
    path: str,
    branch: str
):
    installation_data = await generate_installation_token()

    access_token = installation_data["access_token"]

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}/contents/{path}"
    )

    async with httpx.AsyncClient(timeout=30) as client:

        response = await client.get(
            url,
            headers=headers,
            params={"ref": branch}
        )

        response.raise_for_status()

        data = response.json()

    if data.get("type") != "file":
        raise ValueError("The requested path is not a file")

    if data.get("encoding") != "base64" or not data.get("content"):
        raise ValueError("File content is unavailable or unsupported")

    content = base64.b64decode(data["content"]).decode(
        "utf-8",
        errors="replace"
    )

    return {
        "name": data["name"],
        "path": data["path"],
        "size": data["size"],
        "content": content
    }


async def fetch_repository_files(
    owner: str,
    repo: str,
    paths: list[str],
    branch: str
):
    """Fetch multiple repository files using one installation token."""

    installation_data = await generate_installation_token()
    access_token = installation_data["access_token"]

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    files = []

    async with httpx.AsyncClient(timeout=30) as client:

        for path in paths:
            url = (
                f"https://api.github.com/repos/"
                f"{owner}/{repo}/contents/{path}"
            )

            response = await client.get(
                url,
                headers=headers,
                params={"ref": branch}
            )

            response.raise_for_status()
            data = response.json()

            if data.get("type") != "file":
                raise ValueError(f"Not a regular file: {path}")

            if data.get("encoding") != "base64" or data.get("content") is None:
                raise ValueError(f"File content unavailable: {path}")

            content = base64.b64decode(
                data["content"]
            ).decode("utf-8", errors="replace")

            files.append({
                "name": data["name"],
                "path": data["path"],
                "size": data["size"],
                "content": content
            })

    return files


async def fetch_repository_branches(owner: str, repo: str):
    token_data = await generate_installation_token()
    access_token = token_data["access_token"]

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    url = f"https://api.github.com/repos/{owner}/{repo}/branches"

    async with httpx.AsyncClient() as client:
        response = await client.get(
            url,
            headers=headers,
            params={"per_page": 100},
        )

        response.raise_for_status()

        return [
            {
                "name": branch["name"],
                "commit_sha": branch["commit"]["sha"],
                "protected": branch["protected"],
            }
            for branch in response.json()
        ]



async def fetch_repository_commits(owner: str, repo: str, branch: str = "main"):
    token = await generate_installation_token()

    headers = {
        "Authorization": f"Bearer {token['access_token']}",
        "Accept": "application/vnd.github+json",
    }

    url = f"https://api.github.com/repos/{owner}/{repo}/commits"

    response = httpx.get(
        url,
        headers=headers,
        params={"sha": branch, "per_page": 20},
    )

    if response.status_code != 200:
        try:
            error_message = response.json().get(
                "message", "Unknown GitHub API error"
            )
        except ValueError:
            error_message = "Invalid response from GitHub"

        raise Exception(
            f"GitHub API Error ({response.status_code}): {error_message}"
        )

    return [
        {
            "sha": commit["sha"],
            "message": commit["commit"]["message"],
            "author": commit["commit"]["author"]["name"],
            "date": commit["commit"]["author"]["date"],
            "html_url": commit["html_url"],
        }
        for commit in response.json()
    ]



async def fetch_repository_pull_requests(owner: str, repo: str):
    token = await generate_installation_token()

    headers = {
        "Authorization": f"Bearer {token['access_token']}",
        "Accept": "application/vnd.github+json",
    }

    url = f"https://api.github.com/repos/{owner}/{repo}/pulls"

    response = httpx.get(
        url,
        headers=headers,
        params={"state": "all", "per_page": 20},
    )

    if response.status_code != 200:
        try:
            error_message = response.json().get(
                "message", "Unknown GitHub API error"
            )
        except ValueError:
            error_message = "Invalid response from GitHub"

        raise Exception(
            f"GitHub API Error ({response.status_code}): {error_message}"
        )

    return [
        {
            "number": pr["number"],
            "title": pr["title"],
            "state": pr["state"],
            "user": pr["user"]["login"],
            "created_at": pr["created_at"],
            "html_url": pr["html_url"],
            "base_branch": pr["base"]["ref"],
            "head_branch": pr["head"]["ref"],
        }
        for pr in response.json()
    ]



async def fetch_repository_issues(owner: str, repo: str):
    token = await generate_installation_token()

    headers = {
        "Authorization": f"Bearer {token['access_token']}",
        "Accept": "application/vnd.github+json",
    }

    url = f"https://api.github.com/repos/{owner}/{repo}/issues"

    response = httpx.get(
        url,
        headers=headers,
        params={"state": "all", "per_page": 20},
    )

    if response.status_code != 200:
        try:
            error_message = response.json().get(
                "message", "Unknown GitHub API error"
            )
        except ValueError:
            error_message = "Invalid response from GitHub"

        raise Exception(
            f"GitHub API Error ({response.status_code}): {error_message}"
        )

    issues = response.json()

    return [
        {
            "number": issue["number"],
            "title": issue["title"],
            "state": issue["state"],
            "user": issue["user"]["login"],
            "created_at": issue["created_at"],
            "html_url": issue["html_url"],
            "comments": issue["comments"],
            "labels": [label["name"] for label in issue["labels"]],
        }
        for issue in issues
        if "pull_request" not in issue
    ]
