import json
import os
from pathlib import Path
from fastapi import APIRouter, HTTPException

from ..models import BookInfo, ChapterInfo, Chunk

router = APIRouter()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CHUNKS_DIR = PROJECT_ROOT / "assets" / "chunks"


@router.get("/books", response_model=list[BookInfo])
def list_books():
    if not CHUNKS_DIR.exists():
        return []
    books = []
    for entry in CHUNKS_DIR.iterdir():
        if entry.is_dir():
            meta_path = entry / "meta.json"
            if meta_path.exists():
                with open(meta_path, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                books.append(BookInfo(
                    bookId=meta["bookId"],
                    title=meta.get("title", meta["bookId"]),
                    author=meta.get("author", ""),
                    chapters=[ChapterInfo(**ch) for ch in meta.get("chapters", [])],
                ))
    return books


@router.get("/books/{book_id}/chapters", response_model=list[ChapterInfo])
def list_chapters(book_id: str):
    meta_path = CHUNKS_DIR / book_id / "meta.json"
    if not meta_path.exists():
        raise HTTPException(status_code=404, detail=f"Book '{book_id}' not found")
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    return [ChapterInfo(**ch) for ch in meta.get("chapters", [])]


@router.get("/books/{book_id}/chapters/{chapter_id}", response_model=Chunk)
def get_chapter(book_id: str, chapter_id: str):
    chapter_path = CHUNKS_DIR / book_id / f"{chapter_id}.json"
    if not chapter_path.exists():
        raise HTTPException(status_code=404, detail=f"Chapter '{chapter_id}' not found")
    with open(chapter_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return Chunk(**data)
