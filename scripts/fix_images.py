#!/usr/bin/env python3
"""
SEO/PageSpeed pass, part 1: resolve the ~230 <img> references left over
from content migration. None of the underlying files were ever copied into
the new project, so every one of these was a 404.

Two buckets:
  - STRIP_BASENAMES: generic 2001-era chrome (spacer/bullet/arrow GIFs,
    fake "signature" flourishes, letter-type icons, a third-party Reed.co.uk
    logo). No informational content — remove the <img> tag outright.
  - Everything else: genuine editorial photos/illustrations tied to a
    specific article. Copy the real file from the legacy archive into
    public/images/, and rewrite the tag with explicit width/height (read
    from the file), loading="lazy", decoding="async", and an alt derived
    from the filename (originals had none).
  - Anything referenced but not found anywhere in the legacy archive is
    logged and stripped (can't restore a file that isn't there).
"""
import os
import re
import shutil
from PIL import Image

CONTENT_DIR = "/sessions/festive-busy-hypatia/mnt/www.i-resign.com/rebuild/src/content/pages"
LEGACY_IMAGES_DIR = "/sessions/festive-busy-hypatia/mnt/www.i-resign.com/inc_images/images"
PUBLIC_IMAGES_DIR = "/sessions/festive-busy-hypatia/mnt/www.i-resign.com/rebuild/public/images"

STRIP_BASENAMES = {
    "bullet.gif", "clear.gif", "dots.gif", "tup.gif", "tdown.gif", "oops.gif",
    "printer.gif", "signature.gif", "home-reed-logo.gif", "alien_letter.gif",
    "waiverletter.gif", "sickletter.gif", "shortletter.gif", "babyletter.gif",
    "collegeletter.gif", "extendletter.gif", "moveletter.gif", "noletter.gif",
    "reduceletter.gif",
}

IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.I)
SRC_RE = re.compile(r'src="([^"]+)"', re.I)


def humanize(basename: str) -> str:
    name = os.path.splitext(basename)[0]
    name = re.sub(r"[_\-]+", " ", name)
    return name.strip().capitalize()


def build_legacy_index():
    index = {}
    for root, dirs, files in os.walk(LEGACY_IMAGES_DIR):
        dirs[:] = [d for d in dirs if d != "_vti_cnf"]
        for f in files:
            index.setdefault(f.lower(), os.path.join(root, f))
    return index


def main():
    legacy_index = build_legacy_index()
    os.makedirs(PUBLIC_IMAGES_DIR, exist_ok=True)

    stripped, kept, missing = [], [], []
    copied_files = {}

    for root, _, files in os.walk(CONTENT_DIR):
        for fname in files:
            if not fname.endswith(".md"):
                continue
            path = os.path.join(root, fname)
            with open(path, encoding="utf-8") as f:
                text = f.read()

            def _repl(m):
                tag = m.group(0)
                src_m = SRC_RE.search(tag)
                if not src_m:
                    return tag
                src = src_m.group(1)
                basename = os.path.basename(src)
                basename_lower = basename.lower()

                if basename_lower in STRIP_BASENAMES:
                    stripped.append(src)
                    return ""

                legacy_path = legacy_index.get(basename_lower)
                if not legacy_path:
                    missing.append(src)
                    return ""

                if basename_lower not in copied_files:
                    dest = os.path.join(PUBLIC_IMAGES_DIR, basename)
                    shutil.copyfile(legacy_path, dest)
                    with Image.open(dest) as im:
                        w, h = im.size
                    copied_files[basename_lower] = (basename, w, h)
                _, w, h = copied_files[basename_lower]
                kept.append(src)
                alt = humanize(basename)
                return f'<img src="/images/{basename}" alt="{alt}" width="{w}" height="{h}" loading="lazy" decoding="async">'

            new_text = IMG_TAG_RE.sub(_repl, text)
            if new_text != text:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new_text)

    print(f"Stripped (decorative/legacy chrome): {len(stripped)}")
    print(f"Kept + copied (real editorial images): {len(kept)} ({len(copied_files)} unique files)")
    print(f"Missing (referenced, not found anywhere in archive): {len(missing)}")
    if missing:
        print("  " + "\n  ".join(sorted(set(missing))))


if __name__ == "__main__":
    main()
