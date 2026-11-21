
import os
import secrets
import hashlib
import base64
import time

from urllib.parse import urlencode

import httpx

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from dotenv import load_dotenv


load_dotenv()

router = APIRouter(prefix="/auth/github", tags=["GitHub Authentication"])

CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")
REDIRECT_URI = os.getenv("GITHUB_REDIRECT_URI")

FRONTEND_URL = "http://localhost:3000"

# Temporary storage for local development.
# Replace with Redis/database-backed storage for production.
oauth_states = {}
user_tokens = {}


@router.get("/login")
async def github_login():

    if not CLIENT_ID or not CLIENT_SECRET or not REDIRECT_URI:
        raise HTTPException(
            status_code=500,
            detail="GitHub OAuth credentials are missing"
        )

    state = secrets.token_urlsafe(32)

    code_verifier = secrets.token_urlsafe(64)

    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode()).digest()
    ).decode().rstrip("=")

    # Remove expired OAuth states
    current_time = time.time()

    for key in list(oauth_states):
        if current_time - oauth_states[key]["created_at"] > 600:
            del oauth_states[key]

    oauth_states[state] = {
        "code_verifier": code_verifier,
        "created_at": current_time
    }

    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "scope": "offline_access"
    }

    github_url = (
        "https://github.com/login/oauth/authorize?"
        + urlencode(params)
    )

    return RedirectResponse(url=github_url)


@router.get("/callback")
async def github_callback(
    request: Request,
    code: str = None,
    state: str = None,
    error: str = None
):

    if error:
        return RedirectResponse(
            url=f"{FRONTEND_URL}/?github=denied"
        )

    if not code or not state or state not in oauth_states:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OAuth state"
        )

    oauth_data = oauth_states.pop(state)

    if time.time() - oauth_data["created_at"] > 600:
        raise HTTPException(
            status_code=400,
            detail="OAuth session expired"
        )

    async with httpx.AsyncClient() as client:

        token_response = await client.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "code": code,
                "redirect_uri": REDIRECT_URI,
                "code_verifier": oauth_data["code_verifier"]
            },
            headers={
                "Accept": "application/json"
            }
        )

        if token_response.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail="GitHub token exchange failed"
            )

        token_data = token_response.json()

        access_token = token_data.get("access_token")

        if not access_token:
            raise HTTPException(
                status_code=400,
                detail="GitHub did not return an access token"
            )

        user_response = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28"
            }
        )

        if user_response.status_code != 200:
            raise HTTPException(
                status_code=400,
                detail="Unable to fetch GitHub profile"
            )

        github_user = user_response.json()

    session_id = secrets.token_urlsafe(32)

    # Temporary token storage for development
    user_tokens[session_id] = {
        "access_token": access_token,
        "refresh_token": token_data.get("refresh_token"),
        "expires_in": token_data.get("expires_in")
    }

    response = RedirectResponse(
        url=f"{FRONTEND_URL}/?github=connected"
    )

    response.set_cookie(
        key="ccai_session",
        value=session_id,
        httponly=True,
        secure=False,  # Local HTTP development only
        samesite="lax",
        max_age=28800
    )

    return response


@router.get("/me")
async def github_me(request: Request):

    session_id = request.cookies.get("ccai_session")

    if not session_id or session_id not in user_tokens:
        raise HTTPException(
            status_code=401,
            detail="GitHub account not connected"
        )

    access_token = user_tokens[session_id]["access_token"]

    async with httpx.AsyncClient() as client:

        response = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json"
            }
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=400,
            detail="Unable to fetch GitHub user"
        )

    user = response.json()

    return {
        "login": user["login"],
        "name": user.get("name"),
        "avatar_url": user.get("avatar_url"),
        "html_url": user["html_url"]
    }
