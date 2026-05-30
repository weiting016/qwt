import sqlite3
from pathlib import Path
from fastapi import APIRouter, HTTPException

from ..models import DictionaryEntry

router = APIRouter()

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = PROJECT_ROOT / "database" / "ecdict.db"

_conn: sqlite3.Connection | None = None


def _get_conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        if not DB_PATH.exists():
            raise HTTPException(
                status_code=503,
                detail="Dictionary database not available. Run download_ecdict.py first."
            )
        _conn = sqlite3.connect(str(DB_PATH))
        _conn.row_factory = sqlite3.Row
    return _conn


def _is_basic_word(cur: sqlite3.Cursor, word: str) -> bool:
    cur.execute(
        "SELECT 1 FROM stardict WHERE word = ? AND (oxford = 1 OR tag LIKE '%zk%' OR collins BETWEEN 1 AND 2)",
        (word.lower(),)
    )
    return cur.fetchone() is not None


@router.get("/dictionary/{word}", response_model=DictionaryEntry)
def lookup_word(word: str):
    try:
        conn = _get_conn()
    except HTTPException:
        return DictionaryEntry(word=word, isBasic=False)

    cur = conn.cursor()
    cur.execute(
        "SELECT word, phonetic, translation, definition, pos, oxford, tag, collins FROM stardict WHERE word = ?",
        (word.lower(),)
    )
    row = cur.fetchone()

    if row is None:
        # Try case-insensitive with original casing
        cur.execute(
            "SELECT word, phonetic, translation, definition, pos, oxford, tag, collins FROM stardict WHERE word = ? COLLATE NOCASE",
            (word,)
        )
        row = cur.fetchone()

    if row is None:
        return DictionaryEntry(word=word, isBasic=False)

    is_basic = bool(row["oxford"]) or "zk" in (row["tag"] or "") or (row["collins"] and 1 <= row["collins"] <= 2)

    return DictionaryEntry(
        word=word,
        phonetic=row["phonetic"],
        translation=row["translation"],
        definition=row["definition"],
        pos=row["pos"],
        isBasic=is_basic,
    )
