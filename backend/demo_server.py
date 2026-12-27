"""Serve the compiled frontend and the API on a single port."""
import os
from pathlib import Path

import uvicorn
from fastapi.staticfiles import StaticFiles

from app.main import app


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    ui = base / "ui"
    if not ui.is_dir():
        ui = base.parent / "frontend" / "dist"
    app.mount("/", StaticFiles(directory=ui, html=True), name="frontend")
    uvicorn.run(app, host=os.getenv("HOST", "0.0.0.0"), port=int(os.getenv("PORT", "8000")))
