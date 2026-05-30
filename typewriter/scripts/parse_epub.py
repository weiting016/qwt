#!/usr/bin/env python3
"""
EPUB Parsing Script for Typing-Flow project.

Extracts text from an EPUB file chapter-by-chapter, normalizes Unicode,
tokenizes into sentences and words, and saves each chapter as a separate
JSON file.

Usage:
    python scripts/parse_epub.py \
        --epub "books/Book Name.epub" \
        --output assets/chunks/ \
        --book-id book_001
"""

import argparse
import json
import os
import re
import sys
import unicodedata

# ---------------------------------------------------------------------------
# Text normalization
# ---------------------------------------------------------------------------

UNICODE_REPLACEMENTS = {
    "“": '"',    # left double quotation mark
    "”": '"',    # right double quotation mark
    "‘": "'",    # left single quotation mark
    "’": "'",    # right single quotation mark
    "—": " -- ", # em dash
    "–": "-",    # en dash
    "…": "...",  # ellipsis
    " ": " ",    # non-breaking space
}


def normalize_text(text: str) -> str:
    """Normalize Unicode characters to ASCII-friendly equivalents."""
    for char, replacement in UNICODE_REPLACEMENTS.items():
        text = text.replace(char, replacement)
    text = re.sub(r"  +", " ", text)

    # Fix intra-word spaces from EPUB formatting artifacts.
    # Pattern: "W hat" -> "What", "T here" -> "There", etc.
    # A capital letter followed by space + lowercase continuation of the word.
    text = re.sub(r'\b([A-Z]) ([a-z])', r'\1\2', text)

    return text.strip()


# ---------------------------------------------------------------------------
# EPUB chapter extraction
# ---------------------------------------------------------------------------

# Titles of front-matter sections to skip
SKIP_TITLES = {
    "title page", "copyright", "contents", "dedication",
    "table of contents", "cover", "about the author",
    "acknowledgments", "acknowledgements", "also by",
    "by the same author", "praise", "reading list",
    "what's next", "bonus", "preview", "excerpt",
    "epilogue", "afterword", "author's note",
}


def _is_front_matter(title: str) -> bool:
    """Check if a chapter title is front/back matter to skip."""
    lower = title.strip().lower()
    for skip in SKIP_TITLES:
        if skip in lower:
            return True
    return False


def _extract_chapter_text(html_content: str) -> str:
    """Extract paragraph text from an HTML chapter."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html_content, "html.parser")

    # Remove script/style tags
    for tag in soup.find_all(["script", "style"]):
        tag.decompose()

    paragraphs = []
    for p_tag in soup.find_all("p"):
        text = p_tag.get_text(separator=" ", strip=True)
        if not text:
            continue
        # Skip very short lines that are likely headers or page numbers
        if len(text) < 10:
            continue
        paragraphs.append(text)

    return "\n".join(paragraphs)


def parse_chapters_from_epub(epub_path: str) -> tuple[dict, list[dict]]:
    """
    Parse an EPUB file into chapters.

    Returns:
        (metadata, chapters) where:
        - metadata: dict with bookId, title, author info
        - chapters: list of dicts with chapterId, title, index, text
    """
    import ebooklib
    from ebooklib import epub

    book = epub.read_epub(epub_path, options={"ignore_ncx": True})

    # Extract metadata
    title_meta = book.get_metadata("DC", "title")
    author_meta = book.get_metadata("DC", "creator")

    book_title = title_meta[0][0] if title_meta else "Unknown"
    book_author = author_meta[0][0] if author_meta else "Unknown"

    # Build a mapping from href (without anchor) to (title, href)
    toc_map = {}  # href_base -> title
    toc_order = []  # list of (title, href_base) in TOC order

    def _process_toc(toc_entries):
        for item in toc_entries:
            if isinstance(item, tuple):
                section, children = item
                href_base = section.href.split("#")[0]
                toc_map[href_base] = section.title
                toc_order.append((section.title, href_base))
                _process_toc(children)
            elif isinstance(item, epub.Link):
                href_base = item.href.split("#")[0]
                toc_map[href_base] = item.title
                toc_order.append((item.title, href_base))

    _process_toc(book.toc)

    # Build spine order: list of (item_id, item_name/href)
    spine_items = []
    for item_id, linear in book.spine:
        item = book.get_item_with_id(item_id)
        if item and item.get_type() == ebooklib.ITEM_DOCUMENT:
            spine_items.append(item)

    # Map spine items to chapter titles via TOC
    chapters = []
    chapter_idx = 0

    for item in spine_items:
        item_name = item.get_name()
        # Try to find this item in the TOC
        title = toc_map.get(item_name, None)

        # If not in TOC, try matching with text/ prefix
        if title is None:
            for href_base, t in toc_map.items():
                # Handle both "text/part0005.html" and "part0005.html"
                if href_base.endswith(item_name) or item_name.endswith(href_base):
                    title = t
                    break

        html_content = item.get_content().decode("utf-8", errors="replace")
        text = _extract_chapter_text(html_content)

        # Skip if no meaningful text
        if len(text.strip()) < 50:
            continue

        # If we still don't have a title, try to extract from HTML
        if title is None:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_content, "html.parser")
            for heading in soup.find_all(["h1", "h2", "h3"]):
                heading_text = heading.get_text(strip=True)
                if heading_text and len(heading_text) > 2:
                    title = heading_text
                    break
            if title is None:
                title = f"Section {chapter_idx + 1}"

        # Skip front matter
        if _is_front_matter(title):
            continue

        chapter_id = f"chapter_{chapter_idx + 1:03d}"
        chapters.append({
            "chapterId": chapter_id,
            "title": title,
            "index": chapter_idx,
            "text": text,
        })
        chapter_idx += 1

    metadata = {
        "bookId": None,  # filled in by caller
        "title": book_title,
        "author": book_author,
    }

    return metadata, chapters


# ---------------------------------------------------------------------------
# Tokenization: NLTK (preferred) or regex (fallback)
# ---------------------------------------------------------------------------

def _try_nltk():
    """Try to set up NLTK tokenizer. Returns True on success."""
    try:
        import nltk
        try:
            nltk.data.find("tokenizers/punkt_tab")
        except LookupError:
            print("[INFO] Downloading NLTK punkt_tab...")
            nltk.download("punkt_tab", quiet=True)

        try:
            nltk.data.find("taggers/averaged_perceptron_tagger_eng")
        except LookupError:
            print("[INFO] Downloading NLTK averaged_perceptron_tagger_eng...")
            nltk.download("averaged_perceptron_tagger_eng", quiet=True)

        print("[INFO] Using NLTK for tokenization.")
        return True
    except ImportError:
        print("[WARN] NLTK not installed. Install with: pip install nltk")
        return False


def _fix_nltk_quotes(tokens: list[str]) -> list[str]:
    """
    NLTK word_tokenize converts " to `` (opening) and '' (closing).
    Revert these back to actual double-quote characters.
    """
    fixed = []
    for token in tokens:
        if token == "``" or token == "''":
            fixed.append('"')
        else:
            fixed.append(token)
    return fixed


def _merge_contraction_tokens(tokens: list[str]) -> list[str]:
    """
    Post-process NLTK word_tokenize output to merge contraction fragments.
    NLTK splits: "don't" -> ["do", "n't"], "it's" -> ["it", "'s"],
    "I'm" -> ["I", "'m"], "won't" -> ["wo", "n't"], etc.
    We merge them back into single tokens.
    """
    contraction_suffixes = {"n't", "'s", "'m", "'re", "'ve", "'ll", "'d", "'t"}

    merged = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if i + 1 < len(tokens) and tokens[i + 1] in contraction_suffixes:
            merged.append(token + tokens[i + 1])
            i += 2
        else:
            merged.append(token)
            i += 1
    return merged


def tokenize_nltk(text: str) -> list[dict]:
    """
    Tokenize text with NLTK. Returns list of sentences, each containing
    word dicts with 'text' and 'suffix'.
    Contractions like "don't" and "it's" are kept as single words.
    """
    import nltk
    from nltk.tokenize import sent_tokenize, word_tokenize

    raw_sentences = sent_tokenize(text)
    sentences = []

    for sent_text in raw_sentences:
        sent_text_stripped = sent_text.strip()
        if not sent_text_stripped:
            continue

        raw_tokens = word_tokenize(sent_text_stripped)
        if not raw_tokens:
            continue

        # Fix NLTK quote conversion (" -> `` and '')
        raw_tokens = _fix_nltk_quotes(raw_tokens)

        # Merge contraction fragments that NLTK splits
        raw_tokens = _merge_contraction_tokens(raw_tokens)

        words = []
        pos = 0

        for i, token in enumerate(raw_tokens):
            # Find token in original text starting from pos
            idx = sent_text_stripped.find(token, pos)
            if idx == -1:
                # Token might have been modified by contraction merging
                idx = -1
                for search_pos in range(pos, len(sent_text_stripped)):
                    if sent_text_stripped[search_pos:search_pos + len(token)] == token:
                        idx = search_pos
                        break
                if idx == -1:
                    idx = pos

            token_end = idx + len(token)

            if i < len(raw_tokens) - 1:
                next_token = raw_tokens[i + 1]
                next_idx = sent_text_stripped.find(next_token, token_end)
                if next_idx == -1:
                    next_idx = token_end
                suffix = sent_text_stripped[token_end:next_idx]
            else:
                suffix = sent_text_stripped[token_end:]

            # Check if this is standalone punctuation to merge
            is_punct = len(token) <= 3 and all(
                c in ".,!?;:'\"-()[]{}" for c in token
            )
            if is_punct and words:
                words[-1]["suffix"] += token + suffix
            else:
                words.append({
                    "text": token,
                    "suffix": suffix,
                })

            pos = token_end

        if words:
            sentences.append({
                "originalText": sent_text_stripped,
                "words": words,
            })

    return sentences


def tokenize_regex(text: str) -> list[dict]:
    """
    Pure-regex tokenizer as fallback (no external deps needed).
    Splits text into sentences, then into words with suffix tracking.
    Keeps contractions together. Merges trailing punctuation into
    the previous word's suffix.
    """
    sent_pattern = re.compile(
        r'(?<=[.!?])\s+(?=[A-Z"])|(?<=[.!?])\s*$|(?<=")\s*$',
        re.MULTILINE
    )
    raw_sentences = sent_pattern.split(text)

    sentences = []
    for sent_text in raw_sentences:
        sent_text = sent_text.strip()
        if not sent_text:
            continue

        word_pattern = re.compile(
            r"[A-Za-z0-9]+(?:['\-’][A-Za-z0-9]+)*"
            r"|\""
        )
        words = []
        last_end = 0

        for m in word_pattern.finditer(sent_text):
            gap = sent_text[last_end:m.start()]

            if words and gap:
                words[-1]["suffix"] += gap

            word_text = m.group()
            words.append({
                "text": word_text,
                "suffix": "",
            })
            last_end = m.end()

        if words and last_end < len(sent_text):
            trailing = sent_text[last_end:]
            words[-1]["suffix"] += trailing

        for i in range(len(words)):
            if i < len(words) - 1:
                if not words[i]["suffix"]:
                    words[i]["suffix"] = " "

        if words:
            sentences.append({
                "originalText": sent_text,
                "words": words,
            })

    return sentences


def tokenize(text: str) -> list[dict]:
    """Tokenize text using NLTK (preferred) or regex (fallback)."""
    if _try_nltk():
        return tokenize_nltk(text)

    print("[INFO] Using regex-based tokenizer (fallback, no external deps).")
    return tokenize_regex(text)


# ---------------------------------------------------------------------------
# Chapter JSON building
# ---------------------------------------------------------------------------

def build_chapter_json(
    chapter_info: dict,
    book_id: str,
    sentences: list[dict],
) -> dict:
    """
    Build a chapter JSON structure from tokenized sentences.

    Word IDs restart at w_001 per chapter.
    Sentence IDs restart at s_001 per chapter.
    """
    word_counter = 0
    sent_counter = 0
    chapter_sentences = []

    for sent in sentences:
        sent_counter += 1
        sent_id = f"s_{sent_counter:03d}"
        chunk_words = []

        for w in sent["words"]:
            word_counter += 1
            word_id = f"w_{word_counter:03d}"
            chunk_words.append({
                "id": word_id,
                "text": w["text"],
                "suffix": w["suffix"],
                "isBasic": True,
                "translation": None,
                "phonetic": None,
            })

        chapter_sentences.append({
            "sentenceId": sent_id,
            "originalText": sent["originalText"],
            "words": chunk_words,
        })

    return {
        "bookId": book_id,
        "chapterId": chapter_info["chapterId"],
        "chapterTitle": chapter_info["title"],
        "chapterIndex": chapter_info["index"],
        "sentences": chapter_sentences,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Parse EPUB into chapter-based JSON files")
    parser.add_argument("--epub", required=True, help="Path to EPUB file")
    parser.add_argument("--output", required=True, help="Output directory (e.g. assets/chunks/)")
    parser.add_argument("--book-id", required=True, help="Book identifier (e.g. book_001)")
    args = parser.parse_args()

    epub_path = args.epub
    output_dir = args.output
    book_id = args.book_id

    if not os.path.exists(epub_path):
        print(f"[ERROR] EPUB file not found: {epub_path}")
        sys.exit(1)

    # Step 1: Parse chapters from EPUB
    print(f"[1/5] Parsing chapters from: {epub_path}")
    metadata, chapters = parse_chapters_from_epub(epub_path)
    metadata["bookId"] = book_id
    print(f"       Found {len(chapters)} chapters.")

    if not chapters:
        print("[ERROR] No chapters found. Check EPUB structure.")
        sys.exit(1)

    # Step 2: Set up output directory
    book_dir = os.path.join(output_dir, book_id)
    print(f"[2/5] Setting up output directory: {book_dir}")

    # Remove old flat chunk files if they exist
    if os.path.exists(output_dir):
        for f in os.listdir(output_dir):
            if f.startswith(book_id) and "_chunk_" in f and f.endswith(".json"):
                old_path = os.path.join(output_dir, f)
                os.remove(old_path)
                print(f"       Removed old chunk: {f}")

    # Create book directory
    os.makedirs(book_dir, exist_ok=True)

    # Step 3: Write meta.json
    print("[3/5] Writing meta.json...")
    meta_data = {
        "bookId": book_id,
        "title": metadata["title"],
        "author": metadata["author"],
        "chapters": [
            {
                "chapterId": ch["chapterId"],
                "title": ch["title"],
                "index": ch["index"],
            }
            for ch in chapters
        ],
    }
    meta_path = os.path.join(book_dir, "meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta_data, f, ensure_ascii=False, indent=2)
    print(f"       Wrote {meta_path}")

    # Step 4: Process each chapter
    print(f"[4/5] Processing {len(chapters)} chapters...")
    total_sentences = 0
    total_words = 0

    for i, chapter in enumerate(chapters):
        # Normalize text
        text = normalize_text(chapter["text"])

        # Tokenize
        sentences = tokenize(text)

        # Build chapter JSON
        chapter_json = build_chapter_json(chapter, book_id, sentences)

        # Write chapter file
        chapter_path = os.path.join(book_dir, f"{chapter['chapterId']}.json")
        with open(chapter_path, "w", encoding="utf-8") as f:
            json.dump(chapter_json, f, ensure_ascii=False, indent=2)

        ch_sents = len(sentences)
        ch_words = sum(len(s["words"]) for s in sentences)
        total_sentences += ch_sents
        total_words += ch_words

        print(f"       [{i+1}/{len(chapters)}] {chapter['chapterId']}: "
              f"{chapter['title']} -- {ch_sents} sentences, {ch_words} words")

    # Step 5: Summary
    print(f"\n[5/5] Summary:")
    print(f"       Book: {metadata['title']} by {metadata['author']}")
    print(f"       Chapters: {len(chapters)}")
    print(f"       Total sentences: {total_sentences}")
    print(f"       Total words: {total_words}")
    print(f"       Output directory: {book_dir}")
    print(f"\n[DONE] Wrote {len(chapters)} chapter files + meta.json")


if __name__ == "__main__":
    main()
