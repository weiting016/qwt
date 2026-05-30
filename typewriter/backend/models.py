from pydantic import BaseModel
from typing import Optional


class Word(BaseModel):
    id: str
    text: str
    suffix: str
    isBasic: bool
    translation: Optional[str] = None
    phonetic: Optional[str] = None


class Sentence(BaseModel):
    sentenceId: str
    originalText: str
    words: list[Word]


class Chunk(BaseModel):
    bookId: str
    chapterId: str
    chapterTitle: str
    chapterIndex: int
    sentences: list[Sentence]


class ChapterInfo(BaseModel):
    chapterId: str
    title: str
    index: int


class BookInfo(BaseModel):
    bookId: str
    title: str
    author: str
    chapters: list[ChapterInfo]


class DictionaryEntry(BaseModel):
    word: str
    phonetic: Optional[str] = None
    translation: Optional[str] = None
    definition: Optional[str] = None
    pos: Optional[str] = None
    isBasic: bool
