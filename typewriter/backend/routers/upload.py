import os
import re
import json
import shutil
import threading
import subprocess
import sys
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException

router = APIRouter()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BOOKS_DIR = PROJECT_ROOT / "books"
CHUNKS_DIR = PROJECT_ROOT / "assets" / "chunks"

# Track parsing status per bookId
_parse_status: dict[str, dict] = {}


def _next_book_id() -> str:
    """Find the next available book_NNN id."""
    existing = set()
    if CHUNKS_DIR.exists():
        for d in CHUNKS_DIR.iterdir():
            if d.is_dir() and d.name.startswith("book_"):
                existing.add(d.name)
    idx = 1
    while f"book_{idx:03d}" in existing:
        idx += 1
    return f"book_{idx:03d}"


def _run_parse(book_id: str, file_path: Path, ext: str):
    """Run parse script in background thread."""
    _parse_status[book_id] = {"status": "parsing", "progress": 0.0}
    try:
        script = "parse_epub.py" if ext == ".epub" else "parse_txt.py"
        script_path = PROJECT_ROOT / "scripts" / script
        cmd = [
            sys.executable, str(script_path),
            "--input" if ext == ".txt" else "--epub", str(file_path),
            "--output", str(CHUNKS_DIR),
            "--book-id", book_id,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode != 0:
            _parse_status[book_id] = {
                "status": "error",
                "error": result.stderr[-500:] if result.stderr else "Parse failed",
            }
            return

        # Write .ready marker
        ready_path = CHUNKS_DIR / book_id / ".ready"
        ready_path.write_text("done")
        _parse_status[book_id] = {"status": "ready", "progress": 1.0}
    except Exception as e:
        _parse_status[book_id] = {"status": "error", "error": str(e)}


@router.post("/books/upload")
async def upload_book(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = Path(file.filename).suffix.lower()
    if ext not in (".epub", ".txt"):
        raise HTTPException(status_code=400, detail="Only .epub and .txt files are supported")

    BOOKS_DIR.mkdir(parents=True, exist_ok=True)

    book_id = _next_book_id()

    # Save uploaded file
    dest = BOOKS_DIR / f"{book_id}{ext}"
    with open(dest, "wb") as f:
        content = await file.read()
        f.write(content)

    # Get title from filename
    title = Path(file.filename).stem

    # Start background parsing
    thread = threading.Thread(target=_run_parse, args=(book_id, dest, ext), daemon=True)
    thread.start()

    return {"bookId": book_id, "title": title, "status": "parsing"}


@router.get("/books/{book_id}/parse-status")
async def get_parse_status(book_id: str):
    status = _parse_status.get(book_id)
    if status:
        return status

    # Check if already parsed (e.g., pre-existing books)
    ready = CHUNKS_DIR / book_id / ".ready"
    meta = CHUNKS_DIR / book_id / "meta.json"
    if meta.exists():
        if not ready.exists():
            ready.write_text("done")
        return {"status": "ready", "progress": 1.0}

    return {"status": "unknown", "progress": 0.0}
