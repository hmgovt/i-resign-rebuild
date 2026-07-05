#!/usr/bin/env python3
"""
Migrate i-resign.com legacy Classic ASP content pages into Astro content
collection markdown files.

Scope decision (per Tim, 2026-07-05): content + tools only. Forum, shop,
UGC ("quitsjobs"), password-reminder accounts and webmail are dropped.

Approach: legacy pages wrap real content between
  <!-- CONTENT STARTS HERE --> ... <!-- CONTENT ENDS HERE -->
Everything outside that (nav, ad includes, banners, analytics) is legacy
chrome and is discarded — the new site gets its own layout/nav.

Pages whose content block still contains executable ASP (<% ... %>) are
calculators/forms that need a hand-built JS component, not a text dump —
this script logs and skips them rather than emitting broken output.
"""
import os
import re
import sys
import json
import unicodedata

LEGACY_ROOT = "/sessions/festive-busy-hypatia/mnt/www.i-resign.com/uk"
OUT_ROOT = "/sessions/festive-busy-hypatia/mnt/www.i-resign.com/rebuild/src/content/pages"
REPORT_PATH = "/sessions/festive-busy-hypatia/mnt/www.i-resign.com/rebuild/scripts/migration_report.json"

# Directories dropped entirely per agreed v1 scope (need DB/UGC/accounts),
# plus "tools": checked by hand — every page in it is unfilled CMS
# placeholder text ("I-resign.com users are cool!", "bulleted item",
# fake dated job listings), not real content.
EXCLUDE_DIRS = {
    "community", "community1", "discussion", "shop", "store",
    "quitsjobs", "passwordreminder", "_vti_cnf", "tools",
}

# Subdirectory names that are stale duplicate copies wherever they occur
# (verified by diff against their non-suffixed sibling — same articles,
# cosmetic markup/meta differences only). Old FrontPage-era backups.
JUNK_DIR_NAMES = {"AA", "jobhunting", "jobseekers_old"}

# Individual filenames that are redundant duplicate/old variants of a
# page that already exists elsewhere in the same section.
JUNK_FILENAMES = {"defaultold.asp", "default_circular.asp", "default_old.asp"}

# Filenames that are legacy plumbing, not content, wherever they occur.
EXCLUDE_FILENAME_PATTERNS = [
    re.compile(r"^localnav\.asp$", re.I),
    re.compile(r"^localbreadcrumb\.asp$", re.I),
    re.compile(r".*_class\.asp$", re.I),
    re.compile(r".*_inc\.asp$", re.I),
    re.compile(r"^constants_inc\.asp$", re.I),
    re.compile(r"^test.*\.asp$", re.I),
    re.compile(r"^_tc\.asp$", re.I),
    re.compile(r"^default2\.asp$", re.I),
    re.compile(r"^archive\.asp$", re.I),  # dynamic archive listing, no markers
]

# Individual files known to be UK/US tax-year-dependent calculators —
# flagged for manual rebuild rather than auto-migrated as content.
FLAG_AS_STALE_CALCULATOR = {
    "financialcentre/car_tax_calculator.asp",
    "financialcentre/tax_calculator.asp",
    "financialcentre/tax_calculator_tool.asp",
    "financialcentre/tax_rules.asp",
    "financialcentre/federal_tax_estimator_1.asp",
    "financialcentre/federal_tax_estimator_2.asp",
    "financialcentre/federal_tax_estimator_3.asp",
    "financialcentre/federal_tax_estimator_4.asp",
    "financialcentre/federal_tax_estimator_6.asp",
    "financialcentre/meanstest_calculator.asp",
}

CONTENT_START = "CONTENT STARTS HERE"
CONTENT_END = "CONTENT ENDS HERE"

title_re = re.compile(r"<title>(.*?)</title>", re.I | re.S)
desc_re = re.compile(r'<meta\s+name="Description"\s+content="(.*?)"\s*/?>', re.I | re.S)
ssi_re = re.compile(r"<!--\s*#\s*(?:INCLUDE|Include)[^>]*-->", re.I)
skip_anchor_re = re.compile(r'<a\s+name="skip"\s+id="skip">\s*</a>', re.I)
asp_code_re = re.compile(r"<%.*?%>", re.S)
comment_asp_marker_re = re.compile(re.escape(CONTENT_START) + r"|" + re.escape(CONTENT_END))


def slugify(name: str) -> str:
    name = os.path.splitext(name)[0]
    name = name.lower()
    name = re.sub(r"[^a-z0-9]+", "-", name).strip("-")
    return name or "index"


def read_text(path: str) -> str:
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def extract_content_block(html: str):
    si = html.find(CONTENT_START)
    ei = html.find(CONTENT_END)
    if si == -1 or ei == -1 or ei < si:
        return None
    # move si to end of the comment line containing CONTENT_START
    line_end = html.find("-->", si)
    block = html[line_end + 3: ei]
    # trim back to start of the "<!--" that begins the CONTENT_END comment
    comment_start = block.rfind("<!--")
    if comment_start != -1:
        block = block[:comment_start]
    return block


def rewrite_link(href: str, current_section: str) -> str:
    if href.startswith(("http://", "https://", "mailto:", "#", "javascript:")):
        return href
    # strip query/anchor for path resolution, reattach after
    path_part, sep, rest = href.partition("#")
    query_free, qsep, _qs = path_part.partition("?")
    if not query_free.lower().endswith(".asp"):
        return href  # not a page link (image, swf, etc.) — leave as-is
    if query_free.startswith("/uk/"):
        rel = query_free[len("/uk/"):]
    elif query_free.startswith("/"):
        return href  # link outside /uk/ (e.g. /images/..) leave alone
    else:
        # relative to current section directory
        rel = os.path.normpath(os.path.join(current_section, query_free)).replace("\\", "/")
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if not parts:
        return href
    section = parts[0]
    fname = parts[-1]
    if fname.lower() in ("default.asp", "index.asp"):
        new_path = "/" + "/".join(parts[:-1]) + "/"
    else:
        slug = slugify(fname)
        new_path = "/" + "/".join(parts[:-1] + [slug]) + "/"
    new_path = re.sub(r"/+", "/", new_path)
    return new_path + (("#" + rest) if sep else "")


def clean_body(block: str, section: str) -> str:
    block = ssi_re.sub("", block)
    block = skip_anchor_re.sub("", block)
    # Legacy templates tab/space-indent nested <div>s. CommonMark treats
    # any line indented 4+ columns as a literal code block, which swallows
    # whole sections into <pre><code> instead of parsing them as HTML.
    # HTML doesn't care about indentation, so strip it.
    block = "\n".join(line.lstrip(" \t") for line in block.split("\n"))

    def _link_sub(m):
        return 'href="' + rewrite_link(m.group(1), section) + '"'

    block = re.sub(r'href="([^"]+)"', _link_sub, block)
    return block.strip()


def find_title(html: str, fallback: str) -> str:
    m = title_re.search(html)
    if not m:
        return fallback
    t = re.sub(r"\s+", " ", m.group(1)).strip()
    t = re.sub(r"^I-resign\.com\s*-\s*", "", t)
    return t or fallback


def find_description(html: str) -> str:
    m = desc_re.search(html)
    if not m:
        return ""
    d = re.sub(r"\s+", " ", m.group(1)).strip()
    return d


def yaml_escape(s: str) -> str:
    return s.replace('"', '\\"')


def main():
    report = {"migrated": [], "skipped_no_markers": [], "skipped_has_code": [],
              "flagged_stale_calculator": [], "excluded_dirs": sorted(EXCLUDE_DIRS)}

    for entry in sorted(os.listdir(LEGACY_ROOT)):
        section_dir = os.path.join(LEGACY_ROOT, entry)
        if not os.path.isdir(section_dir) or entry in EXCLUDE_DIRS:
            continue
        for root, dirs, files in os.walk(section_dir):
            # Drop "AA" subtrees in-place: they're stale duplicate copies of
            # the parent section's default pages (different meta/title,
            # same content), left over from an old FrontPage-era backup.
            dirs[:] = [d for d in dirs if d not in JUNK_DIR_NAMES]
            # relative section path (may include subfolders like workinglife/AA)
            rel_root = os.path.relpath(root, LEGACY_ROOT).replace("\\", "/")
            for fname in sorted(files):
                if not fname.lower().endswith(".asp"):
                    continue
                if any(p.match(fname) for p in EXCLUDE_FILENAME_PATTERNS):
                    continue
                if fname in JUNK_FILENAMES:
                    continue
                legacy_rel = f"{rel_root}/{fname}"
                full_path = os.path.join(root, fname)

                if legacy_rel in FLAG_AS_STALE_CALCULATOR:
                    report["flagged_stale_calculator"].append(legacy_rel)
                    continue

                html = read_text(full_path)
                block = extract_content_block(html)
                if block is None:
                    report["skipped_no_markers"].append(legacy_rel)
                    continue
                if asp_code_re.search(block):
                    report["skipped_has_code"].append(legacy_rel)
                    continue

                section = entry
                title = find_title(html, fname)
                description = find_description(html)
                body = clean_body(block, rel_root)

                out_dir = os.path.join(OUT_ROOT, rel_root)
                os.makedirs(out_dir, exist_ok=True)
                slug = slugify(fname)
                out_path = os.path.join(out_dir, f"{slug}.md")

                frontmatter = (
                    "---\n"
                    f'title: "{yaml_escape(title)}"\n'
                    f'description: "{yaml_escape(description)}"\n'
                    f'section: "{section}"\n'
                    f'legacySource: "uk/{legacy_rel}"\n'
                    "---\n\n"
                )
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(frontmatter + body + "\n")
                report["migrated"].append(legacy_rel)

    with open(REPORT_PATH, "w") as f:
        json.dump(report, f, indent=2)

    print(f"Migrated: {len(report['migrated'])}")
    print(f"Skipped (no CONTENT markers): {len(report['skipped_no_markers'])}")
    print(f"Skipped (embedded ASP code): {len(report['skipped_has_code'])}")
    print(f"Flagged stale calculators: {len(report['flagged_stale_calculator'])}")


if __name__ == "__main__":
    main()
