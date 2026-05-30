import json
import sqlite3
import re
from pathlib import Path
from fastapi import APIRouter, HTTPException

from ..models import BookInfo, ChapterInfo, Chunk

router = APIRouter()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CHUNKS_DIR = PROJECT_ROOT / "assets" / "chunks"
DB_PATH = PROJECT_ROOT / "database" / "ecdict.db"

# ── Difficulty levels (from easy to hard) ──────────────────────────
DIFFICULTY_LEVELS = [
    {"id": "oxford", "label": "基础词汇 (Oxford 3000)", "order": 0},
    {"id": "zk", "label": "中考词汇", "order": 1},
    {"id": "gk", "label": "高考词汇", "order": 2},
    {"id": "cet4", "label": "四级词汇 (CET-4)", "order": 3},
    {"id": "cet6", "label": "六级词汇 (CET-6)", "order": 4},
    {"id": "ielts", "label": "雅思词汇 (IELTS)", "order": 5},
    {"id": "toefl", "label": "托福词汇 (TOEFL)", "order": 6},
    {"id": "gre", "label": "GRE 词汇", "order": 7},
]

# Tags that indicate a word belongs to a level (from easiest to hardest)
LEVEL_TAGS = ["oxford", "zk", "gk", "cet4", "cet6", "ielts", "toefl", "gre"]

# ── SQLite connection (shared with dictionary.py pattern) ─────────
_conn: sqlite3.Connection | None = None


def _get_conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        if not DB_PATH.exists():
            return None
        _conn = sqlite3.connect(str(DB_PATH))
        _conn.row_factory = sqlite3.Row
    return _conn


def _get_word_level(word_text: str, conn: sqlite3.Connection) -> dict | None:
    """Look up a word in ECDICT and return its level info + translation/phonetic."""
    cur = conn.cursor()
    # Try exact match (lowercase)
    cur.execute(
        "SELECT word, phonetic, translation, oxford, tag, collins FROM stardict WHERE word = ?",
        (word_text.lower(),)
    )
    row = cur.fetchone()
    if row is None:
        # Try original casing
        cur.execute(
            "SELECT word, phonetic, translation, oxford, tag, collins FROM stardict WHERE word = ? COLLATE NOCASE",
            (word_text,)
        )
        row = cur.fetchone()
    if row is None:
        return None

    tag = row["tag"] or ""
    oxford = bool(row["oxford"])

    # Determine the highest level this word belongs to
    highest_level = -1
    if oxford:
        highest_level = 0  # oxford
    for i, tag_name in enumerate(LEVEL_TAGS):
        if tag_name == "oxford":
            continue  # handled via oxford column
        if tag_name in tag:
            highest_level = max(highest_level, i)

    return {
        "phonetic": row["phonetic"],
        "translation": row["translation"],
        "level_index": highest_level,  # -1 = not in any level
    }


def _compute_is_basic(word_level_index: int, difficulty_order: int) -> bool:
    """Word is basic (no translation needed) if it's at a LOWER level than selected."""
    if word_level_index < 0:
        # Word not in any level — if selected level is oxford (0), show translation;
        # otherwise treat as known (basic) since it's not tagged as any exam word
        return difficulty_order > 0
    return word_level_index < difficulty_order


def _enrich_chapter(data: dict, difficulty: str):
    """Enrich chapter JSON with dictionary data based on difficulty level."""
    conn = _get_conn()
    if conn is None:
        return  # No dictionary available, return as-is

    # Find difficulty order
    difficulty_order = 3  # default: cet4
    for level in DIFFICULTY_LEVELS:
        if level["id"] == difficulty:
            difficulty_order = level["order"]
            break

    def _clean_translation(trans: str | None) -> str | None:
        if not trans:
            return None
        # Split by \n to get per-POS entries, take first 2
        entries = trans.strip().split("\n")
        picked = []
        for entry in entries[:2]:
            # entry like "n. 问题, 询问" or "vt. 激怒, 使发怒"
            entry = entry.strip()
            if not entry:
                continue
            # Split after POS marker to get meanings
            # Find the first ". " (POS marker ends)
            dot_pos = entry.find(". ")
            if dot_pos >= 0:
                meanings_str = entry[dot_pos + 2:]
            else:
                meanings_str = entry
            # Take first 2-3 comma-separated meanings
            parts = [m.strip() for m in meanings_str.split(",") if m.strip()]
            if len(parts) > 3:
                parts = parts[:3]
            if dot_pos >= 0:
                picked.append(entry[:dot_pos + 2] + ", ".join(parts))
            else:
                picked.append(", ".join(parts))
        result = "; ".join(picked)
        return result if result else None

    def _clean_phonetic(phonetic: str | None) -> str | None:
        if not phonetic:
            return None
        return f"/{phonetic.strip('/')}/"

    for sentence in data.get("sentences", []):
        for word in sentence.get("words", []):
            word_text = word.get("text", "")
            # Skip pure punctuation
            if not re.search(r"[a-zA-Z]", word_text):
                word["isBasic"] = True
                word["translation"] = None
                word["phonetic"] = None
                continue

            info = _get_word_level(word_text, conn)
            if info is None:
                word["isBasic"] = True
                word["translation"] = None
                word["phonetic"] = None
                continue

            word["isBasic"] = _compute_is_basic(info["level_index"], difficulty_order)
            if word["isBasic"]:
                word["translation"] = None
                word["phonetic"] = None
            else:
                word["translation"] = _clean_translation(info["translation"])
                word["phonetic"] = _clean_phonetic(info["phonetic"])


# ── Endpoints ─────────────────────────────────────────────────────


@router.get("/difficulty-levels")
def list_difficulty_levels():
    return DIFFICULTY_LEVELS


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


@router.get("/books/{book_id}/chapters/{chapter_id}")
def get_chapter(book_id: str, chapter_id: str, difficulty: str = "cet4"):
    chapter_path = CHUNKS_DIR / book_id / f"{chapter_id}.json"
    if not chapter_path.exists():
        raise HTTPException(status_code=404, detail=f"Chapter '{chapter_id}' not found")
    with open(chapter_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    _enrich_chapter(data, difficulty)
    return data
