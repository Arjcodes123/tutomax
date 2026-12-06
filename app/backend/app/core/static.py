"""Serve the built pages (`npm run build` makes app/frontend/dist) from the same process as the API (S2-25).

One process, one address, no cross-origin rules: the pages call `/api` on their own origin, exactly as in development
through the Vite proxy. Off unless TUTOMAX_STATIC_DIR is set (development and tests do not use it). Any path that is not
a file answers index.html, because the pages use client-side routes; an unknown `/api/...` path stays a JSON 404.
"""
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.core.errors import error_body
from fastapi.responses import JSONResponse


def mount_frontend(app: FastAPI) -> None:
    folder = os.getenv("TUTOMAX_STATIC_DIR")
    if not folder:
        return
    root = Path(folder).resolve()
    index = root / "index.html"
    if not index.is_file():
        raise RuntimeError(f"TUTOMAX_STATIC_DIR is set but {index} does not exist: run `npm run build` first.")

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)  # HEAD: uptime monitors
    def page(path: str):
        if path == "api" or path.startswith("api/"):
            return JSONResponse(error_body("not_found", "Not found."), status_code=404)
        candidate = (root / path).resolve()
        if path and candidate.is_file() and root in candidate.parents:  # never a file outside the folder
            headers = {"Cache-Control": "public, max-age=31536000, immutable"} if path.startswith("assets/") else None
            return FileResponse(candidate, headers=headers)
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
