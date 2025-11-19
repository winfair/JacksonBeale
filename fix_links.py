import os
import re
from pathlib import Path

# Mapping from WordPress page IDs to our new static filenames
ID_MAP = {
    "14": "who-he-was.html",
    "16": "share-your-experiences.html",
    "18": "memories.html",
}

# Also handle pretty URLs like /who-he-was/, /memories/, etc.
SLUG_MAP = {
    "who-he-was": "who-he-was.html",
    "memories": "memories.html",
    "share-your-experiences": "share-your-experiences.html",
}

def fix_links_in_text(text: str) -> str:
    original = text

    # Home links -> index.html
    patterns_home = [
        r'href="https?://jacksonbeale\.com/?"',
        r"href='https?://jacksonbeale\.com/?'",
        r'href="/"',
        r"href='/'",
    ]
    for pat in patterns_home:
        text = re.sub(pat, 'href="index.html"', text)

    # ID-based links like ?p=14 or ?page_id=14 or index.html?p=14
    for pid, fname in ID_MAP.items():
        for pat in [
            rf'href="https?://jacksonbeale\.com/\?p={pid}"',
            rf"href='https?://jacksonbeale\.com/\?p={pid}'",
            rf'href="/\?p={pid}"',
            rf"href='/\?p={pid}'",
            rf'href="\?p={pid}"',
            rf"href='\?p={pid}'",
            rf'href="index\.html\?p={pid}"',
            rf"href='index\.html\?p={pid}'",
            rf'href="https?://jacksonbeale\.com/\?page_id={pid}"',
            rf"href='https?://jacksonbeale\.com/\?page_id={pid}'",
            rf'href="/\?page_id={pid}"',
            rf"href='/\?page_id={pid}'",
            rf'href="\?page_id={pid}"',
            rf"href='\?page_id={pid}'",
            rf'href="index\.html\?page_id={pid}"',
            rf"href='index\.html\?page_id={pid}'",
        ]:
            text = re.sub(pat, f'href="{fname}"', text)

    # Pretty permalinks like /who-he-was/ or https://jacksonbeale.com/who-he-was/
    for slug, fname in SLUG_MAP.items():
        for pat in [
            rf'href="https?://jacksonbeale\.com/{slug}/?"',
            rf"href='https?://jacksonbeale\.com/{slug}/?'",
            rf'href="/{slug}/?"',
            rf"href='/{slug}/?'",
        ]:
            text = re.sub(pat, f'href="{fname}"', text)

    return text

def main(root: Path):
    html_files = []
    for dirpath, _, files in os.walk(root):
        for fname in files:
            if Path(fname).suffix.lower() in (".html", ".htm"):
                html_files.append(Path(dirpath) / fname)

    if not html_files:
        print("No HTML files found.")
        return

    for p in html_files:
        try:
            txt = p.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            print(f"Skipping {p}: {e}")
            continue

        fixed = fix_links_in_text(txt)
        if fixed != txt:
            p.write_text(fixed, encoding="utf-8")
            print(f"Updated links in {p.relative_to(root)}")

    print("Done fixing links. Re-open index.html and test navigation.")

if __name__ == "__main__":
    main(Path(".").resolve())
