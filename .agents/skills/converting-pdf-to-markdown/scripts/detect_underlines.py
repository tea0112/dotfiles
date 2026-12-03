#!/usr/bin/env python3
"""
Detect underlined words in a native digital PDF by combining parallel 150-DPI
grayscale rendering (pdftoppm) with word bounding boxes (pdftotext -bbox).

Usage:
  python3 detect_underlines.py <pdf_path> <out_json> [--start 1] [--end N] [--dpi 150] [--workers 4]
"""

import argparse
import glob
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from lxml import etree as LET
from PIL import Image


def get_page_count(pdf_path: str) -> int:
    out = subprocess.check_output(["pdfinfo", pdf_path], text=True)
    m = re.search(r"^Pages:\s+(\d+)", out, re.M)
    if not m:
        raise RuntimeError("Could not determine PDF page count via pdfinfo")
    return int(m.group(1))


def render_pages_parallel(pdf_path: str, out_dir: Path, start: int, end: int, dpi: int, workers: int) -> None:
    total = end - start + 1
    chunk = max(1, (total + workers - 1) // workers)
    procs = []
    prefix = str(out_dir / "p")
    for s in range(start, end + 1, chunk):
        e = min(end, s + chunk - 1)
        procs.append(subprocess.Popen(
            ["pdftoppm", "-png", "-gray", "-r", str(dpi), "-f", str(s), "-l", str(e), pdf_path, prefix],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ))
    for p in procs:
        rc = p.wait()
        if rc != 0:
            raise RuntimeError(f"pdftoppm exited with status {rc}")


def filter_isolated_short(words: list) -> list:
    valid = [w for w in words if "___" not in w["text"] and "..." not in w["text"]]
    kept = []
    for i, w in enumerate(valid):
        core = w["text"].strip(".,;:!?\"')]}(")
        if len(core) >= 3:
            kept.append(w)
            continue
        has_neighbor = False
        for j, o in enumerate(valid):
            if i == j:
                continue
            if abs(w["yMin"] - o["yMin"]) < 5:
                gap = min(abs(w["xMin"] - o["xMax"]), abs(o["xMin"] - w["xMax"]))
                if gap < 18:
                    has_neighbor = True
                    break
        if has_neighbor:
            kept.append(w)
    return kept


def main() -> None:
    ap = argparse.ArgumentParser(description="Detect underlined words in a PDF.")
    ap.add_argument("pdf_path", help="Path to input PDF")
    ap.add_argument("out_json", help="Path to output JSON")
    ap.add_argument("--start", type=int, default=1, help="First PDF page (1-indexed)")
    ap.add_argument("--end", type=int, default=0, help="Last PDF page (0 = last page)")
    ap.add_argument("--dpi", type=int, default=150, help="Render DPI (default: 150)")
    ap.add_argument("--workers", type=int, default=4, help="Parallel pdftoppm workers")
    ap.add_argument("--raw", action="store_true", help="Skip isolated short-word filtering")
    args = ap.parse_args()

    total_pages = get_page_count(args.pdf_path)
    start = max(1, args.start)
    end = total_pages if args.end <= 0 else min(total_pages, args.end)

    with tempfile.TemporaryDirectory(prefix="pdf_underlines_") as tmp:
        tmp_dir = Path(tmp)
        render_pages_parallel(args.pdf_path, tmp_dir, start, end, args.dpi, args.workers)

        bbox_xml = tmp_dir / "bbox.xml"
        subprocess.run(["pdftotext", "-bbox", args.pdf_path, str(bbox_xml)], check=True)

        # Recovering XML parser avoids crashes on stray PDF control characters
        tree = LET.parse(str(bbox_xml), LET.XMLParser(recover=True))
        ns = {"x": "http://www.w3.org/1999/xhtml"}
        pages = tree.getroot().findall(".//x:page", ns)

        results = {}
        total_words = 0

        for pnum in range(start, end + 1):
            matches = (
                glob.glob(f"{tmp_dir}/p-{pnum:04d}.png")
                or glob.glob(f"{tmp_dir}/p-{pnum:03d}.png")
                or glob.glob(f"{tmp_dir}/p-{pnum:02d}.png")
                or glob.glob(f"{tmp_dir}/p-{pnum}.png")
            )
            if not matches:
                continue
            gray = np.array(Image.open(matches[0]).convert("L"))
            H, W = gray.shape
            page_el = pages[pnum - 1]
            pw, ph = float(page_el.attrib["width"]), float(page_el.attrib["height"])
            sx, sy = W / pw, H / ph

            page_u = []
            for word in page_el.findall(".//x:word", ns):
                txt = word.text or ""
                if not txt.strip() or re.fullmatch(r"[._\-–—]+", txt.strip()):
                    continue
                x0, y0 = float(word.attrib["xMin"]), float(word.attrib["yMin"])
                x1, y1 = float(word.attrib["xMax"]), float(word.attrib["yMax"])
                if y0 < ph * 0.06 or y0 > ph * 0.93:
                    continue

                px0, px1 = int(x0 * sx), int(x1 * sx)
                py0, py1 = int(y0 * sy), int(y1 * sy)
                strip_txt = txt.rstrip(".,;:!?\"')]}")
                if not strip_txt:
                    continue
                eff_px1 = int(px0 + (px1 - px0) * (len(strip_txt) / len(txt)))
                wh = py1 - py0
                if eff_px1 - px0 < 3 or wh < 12 or wh > 48:
                    continue

                dy_min = -max(5, int(round(wh * 0.22)))
                dy_max = -max(2, int(round(wh * 0.08)))
                found = False
                for dy in range(dy_min, dy_max + 1):
                    y = py1 + dy
                    if y < 2 or y >= H - 3:
                        continue
                    seg = gray[y, px0 + 1 : max(px0 + 2, eff_px1 - 1)]
                    if seg.size == 0:
                        continue
                    if (seg < 170).mean() >= 0.88:
                        below = gray[y + 2, px0 + 1 : max(px0 + 2, eff_px1 - 1)]
                        if below.mean() > 195 and (below < 150).mean() < 0.25:
                            if len(strip_txt) == 1 and strip_txt not in ("a", "A", "I"):
                                continue
                            found = True
                            break
                if found:
                    page_u.append({
                        "xMin": round(x0, 2), "yMin": round(y0, 2),
                        "xMax": round(x1, 2), "yMax": round(y1, 2),
                        "text": txt,
                    })

            if not args.raw:
                page_u = filter_isolated_short(page_u)
            if page_u:
                results[str(pnum)] = page_u
                total_words += len(page_u)

    Path(args.out_json).write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(f"Detected {total_words} underlined words across {len(results)} pages -> {args.out_json}")


if __name__ == "__main__":
    main()
