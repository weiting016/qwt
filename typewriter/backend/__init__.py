from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import books, dictionary, upload

PROJECT_ROOT = Path(__file__).resolve().parent.parent

app = FastAPI(title="Typing-Flow API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:38914", "http://127.0.0.1:38914", "http://0.0.0.0:38914"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(books.router, prefix="/api")
app.include_router(dictionary.router, prefix="/api")
app.include_router(upload.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok"}
