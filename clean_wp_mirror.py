import os
import re
import sys
from pathlib import Path

# Usage:
#   python clean_wp_mirror.py "C:\Users\You\Documents\jacksonbeale.com"

def slugify(title: str) -> str:
    title = title.strip()
    # remove common site-name prefixes/suffixes if you want
    # e.g. "Jackson Beale – " at the start
    # tweak this if you see a pattern in titles
    title = title.replace("Jackson Beale", "")
    title = title.replace("jackson beale", "")
    title = title.replace("–", "-").replace("—", "-")

    # basic slug
    title = title.lower()
    # remove HTML entities
    title = re.sub(r"&[a-z0-9#]+;", "", title)
    # keep only a–z,0–9 as groups separated by -
    title = re.sub(r"[^a-z0-9]+", "-", title)
    title = title.strip("-")
    if not title:
        title = "page"
    return title

def extract_title(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    if m:
        return m.group(1).strip()
    # fallback to first h1
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.S)
    if m:
        return re.sub(r"<.*?>", "", m.group(1)).strip()
    return "page"

def is_feed_or_rest(filename: str, html: str) -> bool:
    name = filename.lower()
    if "feed=" in name or "rss" in name:
        return True
    if "rest_route" in name:
        return True
    if "<rss" in html.lower() or "<feed" in html.lower():
        return True
    return False

def main(root: Path):
    if not root.is_dir():
        print(f"ERROR: {root} is not a directory")
        return

    # Only process HTML-like files in the ROOT directory – that’s where all your weird index variants live
    html_files = []
    for p in root.iterdir():
        if p.is_file():
            # Windows will show "index" with no extension but it's still HTML
            if p.suffix.lower() in (".html", ".htm", ""):
                try:
                    text = p.read_text(encoding="utf-8", errors="ignore")
                except Exception as e:
                    print(f"Skipping {p.name}: cannot read ({e})")
                    continue
                if "<html" in text.lower():
                    html_files.append((p, text))

    # First pass: decide new names
    mapping = {}  # old_name -> new_name
    used_names = set()

    for p, text in html_files:
        old_name = p.name

        # Skip RSS / REST junk
        if is_feed_or_rest(old_name, text):
            print(f"Will ignore feed/REST file: {old_name}")
            continue

        title = extract_title(text)
        slug = slugify(title)

        # Decide new filename
        # Special case: root homepage, keep as index.html
        if old_name.lower() in ("index", "index.html"):
            new_name = "index.html"
        else:
            new_name = slug + ".html"

        # Ensure uniqueness
        base = slug
        counter = 2
        while new_name in used_names:
            new_name = f"{base}-{counter}.html"
            counter += 1

        used_names.add(new_name)
        mapping[old_name] = new_name

    if not mapping:
        print("No HTML pages to rename (mapping is empty).")
        return

    print("\nPlanned renames:")
    for old, new in mapping.items():
        if old != new:
            print(f"  {old}  ->  {new}")
        else:
            print(f"  {old}  (kept as {new})")

    # Rename files on disk
    for old, new in mapping.items():
        if old == new:
            # maybe just ensure extension
            if old.lower() == "index":
                src = root / old
                dst = root / "index.html"
                if not dst.exists():
                    print(f"Renaming {old} -> index.html")
                    src.rename(dst)
            continue

        src = root / old
        dst = root / new
        if not src.exists():
            # may already have been renamed by a previous step
            continue
        print(f"Renaming file {src.name} -> {dst.name}")
        src.rename(dst)

    # Second pass: rewrite links in ALL html files (root + subdirs)
    print("\nRewriting internal links...")
    # Build mapping including any index -> index.html normalization
    # refresh file list
    all_html_paths = []
    for dirpath, _, files in os.walk(root):
        for fname in files:
            if Path(fname).suffix.lower() in (".html", ".htm", ""):
                all_html_paths.append(Path(dirpath) / fname)

    # Prepare name-only mapping (since links usually use just filenames)
    name_map = {}
    for old, new in mapping.items():
        name_map[old] = new
        # also account for "./old"
        name_map[f"./{old}"] = new

    for p in all_html_paths:
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            print(f"Skipping link-rewrite for {p}: {e}")
            continue

        original_text = text
        for old, new in name_map.items():
            # replace href="old" and href='./old'
            text = re.sub(
                rf'href=["\']{re.escape(old)}["\']',
                f'href="{new}"',
                text,
            )

        if text != original_text:
            print(f"Updated links in {p.relative_to(root)}")
            p.write_text(text, encoding="utf-8")

    print("\nDone. Check the site locally by opening index.html in your browser.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        root_dir = Path(sys.argv[1])
    else:
        root_dir = Path(".")
    main(root_dir.resolve())
