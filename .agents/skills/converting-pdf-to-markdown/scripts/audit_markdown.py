#!/usr/bin/env python3
"""
Audit a converted Markdown file for structural integrity, image links, balanced
HTML tags, leftover footers, broken ligatures, and Index completeness.

Usage:
  python3 audit_markdown.py <md_path> [--footer-text "Book Title"] [--expect-units 60]
"""

import argparse
import re
import sys
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit PDF-to-Markdown conversion output.")
    ap.add_argument("md_path", help="Path to generated Markdown file")
    ap.add_argument("--images-dir", default="images", help="Relative images directory name")
    ap.add_argument("--footer-text", default="", help="Running footer string that should be stripped")
    ap.add_argument("--expect-units", type=int, default=0, help="Expected number of '## Unit N:' headings")
    args = ap.parse_args()

    md_path = Path(args.md_path)
    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    errors = []

    print(f"File: {md_path} ({md_path.stat().st_size:,} bytes, {len(lines):,} lines)")

    # 1. Image links & orphan check
    img_links = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text)
    missing_imgs = [p for p in img_links if not (md_path.parent / p).exists()]
    img_dir = md_path.parent / args.images_dir
    unlinked_imgs = []
    if img_dir.is_dir():
        disk_imgs = {f"{args.images_dir}/{p.name}" for p in img_dir.iterdir() if p.is_file()}
        unlinked_imgs = sorted(disk_imgs - set(img_links))
    print(f"Images: {len(img_links)} linked | {len(missing_imgs)} missing | {len(unlinked_imgs)} unlinked")
    if missing_imgs:
        errors.append(f"Missing {len(missing_imgs)} linked images: {missing_imgs[:5]}")
    if unlinked_imgs:
        errors.append(f"Found {len(unlinked_imgs)} unlinked images in {img_dir}: {unlinked_imgs[:5]}")

    # 2. Balanced inline HTML tags (<u>)
    u_open, u_close = text.count("<u>"), text.count("</u>")
    print(f"Underlines <u>: {u_open} open / {u_close} close")
    if u_open != u_close:
        errors.append(f"Unbalanced <u> tags: {u_open} vs {u_close}")

    # 3. Structural counts
    tables = len(re.findall(r"^\| --- \|", text, re.M))
    quotes = len(re.findall(r"^> ", text, re.M))
    page_marks = len(re.findall(r"<!--\s*(?:PDF |Key: )?Page ", text))
    print(f"Tables: {tables} | Blockquotes: {quotes} | Page comments: {page_marks}")

    # 4. Unit parity check (if requested)
    if args.expect_units > 0:
        units = re.findall(r"^## Unit (\d+):", text, re.M)
        missing_u = sorted(set(range(1, args.expect_units + 1)) - {int(u) for u in units})
        ex_cnt = len(re.findall(r"^### Exercises$", text, re.M))
        key_cnt = len(re.findall(r"^### Answer Key$", text, re.M))
        print(f"Units: {len(units)}/{args.expect_units} | Exercises: {ex_cnt} | Answer Key: {key_cnt}")
        if missing_u:
            errors.append(f"Missing units: {missing_u}")

    # 5. Leftover running footers
    if args.footer_text:
        footers = [i + 1 for i, l in enumerate(lines) if l.strip() == args.footer_text]
        print(f"Leftover standalone footers: {len(footers)}")
        if footers:
            errors.append(f"Found {len(footers)} leftover footer lines: {footers[:5]}")

    # 6. Unicode ligature & PUA artifact scan
    ligs = re.findall(r"[\ufb00-\ufb06\ue000-\uf8ff]", text)
    broken_fi = re.findall(r"\b(?:fi rst|fi nd|oft en|aft er|diff icult|off er|traff ic|fl ight)\b", text, re.I)
    print(f"Raw ligature/PUA chars: {len(ligs)} | Known broken ligature spaces: {len(broken_fi)}")
    if ligs:
        errors.append(f"Found {len(ligs)} unnormalized ligature/PUA chars")
    if broken_fi:
        errors.append(f"Found {len(broken_fi)} broken ligature spaces: {broken_fi[:5]}")

    # 7. Index check (if '# Index' exists)
    idx_pos = text.find("\n# Index\n")
    if idx_pos != -1:
        idx_text = text[idx_pos:]
        idx_entries = [l for l in idx_text.splitlines() if l.startswith("- ")]
        tildes = [l for l in idx_entries if "~" in l]
        letters = re.findall(r"^## ([A-Z])$", idx_text, re.M)
        print(f"Index: {len(idx_entries)} entries | Leftover '~': {len(tildes)} | Letters ({len(letters)}): {''.join(letters)}")
        if tildes:
            errors.append(f"Index has {len(tildes)} unexpanded '~' entries: {tildes[:5]}")

    if errors:
        print("\nAUDIT FAILED:")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print("\nAUDIT PASSED.")


if __name__ == "__main__":
    main()
