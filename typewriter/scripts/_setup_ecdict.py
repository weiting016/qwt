#!/usr/bin/env python3
"""One-shot: extract ecdict zip, create index, verify."""
import zipfile, os, sqlite3, shutil

BASE = "/mnt/vdb/qwt/typewriter/database"
ZIP = os.path.join(BASE, "ecdict-sqlite-28.zip")
DB = os.path.join(BASE, "ecdict.db")

# 1) Check if DB already exists and is valid
if os.path.exists(DB) and os.path.getsize(DB) > 10_000_000:
    print(f"[OK] ecdict.db already exists ({os.path.getsize(DB)/(1024*1024):.1f} MB)")
else:
    # 2) Try to extract from zip
    print(f"Zip size: {os.path.getsize(ZIP)} bytes ({os.path.getsize(ZIP)/(1024*1024):.1f} MB)")
    try:
        with zipfile.ZipFile(ZIP) as zf:
            names = zf.namelist()
            print(f"Zip contents: {names}")
            bad = zf.testzip()
            if bad:
                print(f"Zip integrity FAILED at: {bad}")
                print("Will re-download needed")
            else:
                print("Zip integrity: OK")
                zf.extractall(BASE)
                print("Extracted successfully")
                # Find the db file
                for n in names:
                    if n.endswith(".db"):
                        extracted = os.path.join(BASE, n)
                        if extracted != DB:
                            if os.path.exists(DB):
                                os.remove(DB)
                            shutil.move(extracted, DB)
                        break
    except Exception as e:
        print(f"Extraction error: {e}")

# 3) Verify DB
if not os.path.exists(DB):
    print("[FAIL] No ecdict.db found after extraction")
    exit(1)

print(f"\nDatabase: {DB}")
print(f"Size: {os.path.getsize(DB)/(1024*1024):.1f} MB")

conn = sqlite3.connect(DB)
cur = conn.cursor()

# Check tables
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print(f"Tables: {tables}")

# Count entries
if "stardict" in tables:
    cur.execute("SELECT COUNT(*) FROM stardict")
    total = cur.fetchone()[0]
    print(f"Total entries: {total:,}")

    # Create index
    cur.execute("CREATE INDEX IF NOT EXISTS idx_word ON stardict(word)")
    conn.commit()
    print("Index idx_word created/verified")

    # Sample lookup
    cur.execute("SELECT word, phonetic, translation FROM stardict WHERE word='truth'")
    row = cur.fetchone()
    print(f"\nLookup 'truth': {row}")

    # Basic words count
    cur.execute("SELECT COUNT(*) FROM stardict WHERE oxford=1 OR tag LIKE '%zk%' OR (collins BETWEEN 1 AND 2)")
    basic = cur.fetchone()[0]
    print(f"Basic words: {basic:,}")

    # Words with phonetic
    cur.execute("SELECT COUNT(*) FROM stardict WHERE phonetic IS NOT NULL AND phonetic != ''")
    ph = cur.fetchone()[0]
    print(f"Words with phonetic: {ph:,}")
else:
    print("[ERROR] stardict table not found!")
    # Show schema
    cur.execute("SELECT sql FROM sqlite_master WHERE type='table'")
    for r in cur.fetchall():
        print(r[0])

conn.close()
print("\n[DONE]")
