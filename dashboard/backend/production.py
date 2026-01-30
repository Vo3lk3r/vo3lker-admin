import os
from pathlib import Path

import structlog
import uvicorn
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from dashboard.backend.main import app

logger = structlog.get_logger("dashboard-production")

# Path to frontend build
# dashboard/backend/production.py -> ../frontend/dist
FRONTEND_DIR = Path(__file__).parent.parent / "frontend" / "dist"

if FRONTEND_DIR.exists():
    print(f"Mounting frontend from {FRONTEND_DIR}")

    # Mount assets
    assets_dir = FRONTEND_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    # Serve index.html at root
    @app.get("/")
    async def serve_root():
        return FileResponse(FRONTEND_DIR / "index.html")

    # Catch-all for SPA
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # Check if file exists in root of dist (e.g. vite.svg, favicon.ico)
        file_path = FRONTEND_DIR / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)

        # Otherwise serve index.html for client-side routing
        # But exclude API routes if they somehow slipped through (unlikely due to order)
        if full_path.startswith("api/"):
            return {"error": "API route not found"}, 404

        return FileResponse(FRONTEND_DIR / "index.html")
else:
    logger.warning(f"Frontend build not found at {FRONTEND_DIR}")

if __name__ == "__main__":
    # Port-Konfiguration mit Fallback auf 8005 (8001 oft blockiert)
    port = int(os.getenv("VO3LK3R_DASHBOARD_PORT", "8005"))
    logger.info(f"Starting dashboard backend on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
