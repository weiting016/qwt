#!/usr/bin/env python3
"""
TXT Parsing Script for Typing-Flow project.

Splits a plain text file into chapters (by blank lines or fixed length),
tokenizes into sentences and words, and saves each chapter as JSON.

Usage:
    python scripts/parse_txt.py \
        --input "books/my_book.txt" \
        --output assets/chunks/ \
        --book-id book_002
"""

import argparse
import json
import os
import re
import sys

# Reuse normalization and tokenization from parse_epub
from parse_epub import normalize_text, tokenize, build_chapter_json


def parse_txt(txt_path: str, min_lines: int = 3) -> tuple[dict, list[dict]]:
    """
    Parse a TXT file into chapters by splitting on blank lines.

    Returns (metadata, chapters) where each chapter has chapterId, title, index, text.
    """
    with open(txt_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    # Try to extract title from first non-empty line
    title = "Unknown"
    for line in lines:
        stripped = line.strip()
        if stripped:
            title = stripped
            break

    # Split into sections by blank lines (2+ consecutive newlines)
    sections: list[str] = []
    current: list[str] = []

    for line in lines:
        if line.strip() == "":
            if current:
                sections.append("\n".join(current))
                current = []
        else:
            current.append(line.rstrip())

    if current:
        sections.append("\n".join(current))

    # Merge small sections, split large ones
    chapters = []
    chapter_idx = 0

    for section in sections:
        text = section.strip()
        if not text:
            continue

        # Use first line as chapter title if it's short
        first_line = text.split("\n")[0].strip()
        ch_title = first_line if len(first_line) < 60 else f"Section {chapter_idx + 1}"

        chapter_id = f"chapter_{chapter_idx + 1:03d}"
        chapters.append({
            "chapterId": chapter_id,
            "title": ch_title,
            "index": chapter_idx,
            "text": text,
        })
        chapter_idx += 1

    # If no sections found, treat entire file as one chapter
    if not chapters:
        all_text = "".join(lines).strip()
        if all_text:
            chapters.append({
                "chapterId": "chapter_001",
                "title": title,
                "index": 0,
                "text": all_text,
            })

    metadata = {
        "bookId": None,
        "title": title,
        "author": "Unknown",
    }

    return metadata, chapters


def main():
    parser = argparse.ArgumentParser(description="Parse TXT into chapter-based JSON files")
    parser.add_argument("--input", required=True, help="Path to TXT file")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--book-id", required=True, help="Book identifier")
    args = parser.parse_args()

    txt_path = args.input
    output_dir = args.output
    book_id = args.book_id

    if not os.path.exists(txt_path):
        print(f"[ERROR] TXT file not found: {txt_path}")
        sys.exit(1)

    print(f"[1/5] Parsing text from: {txt_path}")
    metadata, chapters = parse_txt(txt_path)
    metadata["bookId"] = book_id
    print(f"       Found {len(chapters)} sections.")

    if not chapters:
        print("[ERROR] No content found.")
        sys.exit(1)

    book_dir = os.path.join(output_dir, book_id)
    os.makedirs(book_dir, exist_ok=True)

    print("[3/5] Writing meta.json...")
    meta_data = {
        "bookId": book_id,
        "title": metadata["title"],
        "author": metadata["author"],
        "chapters": [
            {"chapterId": ch["chapterId"], "title": ch["title"], "index": ch["index"]}
            for ch in chapters
        ],
    }
    with open(os.path.join(book_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta_data, f, ensure_ascii=False, indent=2)

    print(f"[4/5] Processing {len(chapters)} sections...")
    total_words = 0
    for i, chapter in enumerate(chapters):
        text = normalize_text(chapter["text"])
        sentences = tokenize(text)
        chapter_json = build_chapter_json(chapter, book_id, sentences)

        path = os.path.join(book_dir, f"{chapter['chapterId']}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chapter_json, f, ensure_ascii=False, indent=2)

        ch_words = sum(len(s["words"]) for s in sentences)
        total_words += ch_words
        print(f"       [{i+1}/{len(chapters)}] {chapter['chapterId']}: {ch_words} words")

    print(f"\n[5/5] Done: {len(chapters)} sections, {total_words} total words")
    print(f"       Output: {book_dir}")


if __name__ == "__main__":
    main()
