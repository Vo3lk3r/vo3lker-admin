import secrets

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from src.config import settings

security = HTTPBasic(auto_error=False)


def get_current_username(request: Request, credentials: HTTPBasicCredentials = Depends(security)):
    # Allow health check and billing without basic auth (billing has its own API key auth)
    if request.url.path == "/health" or request.url.path.startswith("/billing"):
        return "anonymous"

    if not settings.dashboard_auth_enabled:
        return "anonymous"

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Basic"},
        )

    current_username = settings.dashboard_user.encode("utf8")
    current_password = settings.dashboard_password.encode("utf8")

    is_correct_username = secrets.compare_digest(credentials.username.encode("utf8"), current_username)
    is_correct_password = secrets.compare_digest(credentials.password.encode("utf8"), current_password)

    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username
