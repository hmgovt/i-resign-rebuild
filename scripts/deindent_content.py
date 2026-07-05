#!/usr/bin/env python3
"""
Fix: legacy templates used tabs/spaces to nest <div>s, and CommonMark
treats any line indented 4+ columns as a literal code block. Astro's
markdown renderer was swallowing whole tab-indented sections (like
uk/thinkingaboutquitting/default.asp) into a single <pre><code> block
instead of parsing them as HTML.

HTML doesn't care about leading whitespace, so the fix is to strip all
leading whitespace from every body line (frontmatter left untouched).
Runs against the .md files as they exist now, including hand edits made
after the original migration pass.
"""
import os

CONTENT_DIR = "/sessions/festive-busy-hypatia/mnt/www.i-resign.com/rebuild/src/content/pages"

changed = 0
for root, _, files in os.walk(CONTENT_DIR):
    for fname in files:
        if not fname.endswith(".md"):
            continue
        path = os.path.join(root, fname)
        with open(path, encoding="utf-8") as f:
            text = f.read()

        parts = text.split("---\n", 2)
        if len(parts) == 3:
            frontmatter, body = parts[1], parts[2]
            new_body = "\n".join(line.lstrip(" \t") for line in body.split("\n"))
            new_text = f"---\n{frontmatter}---\n{new_body}"
        else:
            new_text = "\n".join(line.lstrip(" \t") for line in text.split("\n"))

        if new_text != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new_text)
            changed += 1

print(f"De-indented {changed} files")
