from fastapi import FastAPI
from app.api.tickets import router as tickets_router
from app.db.init_db import init_db
from app.db.init_qdrant import init_qdrant
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

app = FastAPI(title="Smart Queue API")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
WEB_DIR = BASE_DIR / "web"

app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

@app.get("/")
def serve_ui():
    return FileResponse(WEB_DIR / "index.html")

@app.on_event("startup")
def startup():
    init_db()
    # init_qdrant()

app.include_router(tickets_router)

@app.get("/")
def root():
    return {"message": "Smart Queue API is running"}
