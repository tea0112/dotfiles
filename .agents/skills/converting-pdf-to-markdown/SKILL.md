---
name: converting-pdf-to-markdown
description: >-
  Use when converting a PDF book, textbook, manual, or multi-page document into
  Markdown (.md), especially when preserving tables, bold/italic/underlined text,
  embedded images, multi-column layouts, answer keys, or indexes for reading,
  RAG, flashcards, or archival.
---

# Converting PDF to Markdown

Convert digital PDFs into clean, accurate Markdown using fast local tools first (`poppler-utils` + Python `lxml`/`PIL`/`numpy`), avoiding unnecessary heavy downloads, while recovering invisible formatting (`<u>underlines</u>`), tables, multi-column layouts, and images.

## Phase 1: Inspect Local Environment & PDF First

Before choosing a conversion stack or asking questions, inspect both the PDF and local tools in one shell call:

```bash
pdfinfo "<file.pdf>"
pdftotext -f 1 -l 5 "<file.pdf>" - | head -n 60
pdfimages -list "<file.pdf>" | head -n 30
which pdftohtml pdftotext pdftoppm pdfimages pandoc tesseract
python3 -c "for p in ['lxml','PIL','numpy','fitz','pdfplumber']:
  try: __import__(p); print('installed:', p)
  except ImportError: pass"
```

- **Native digital PDF** (clean `pdftotext` output, InDesign/LaTeX/Word producer): use `pdftohtml -xml` + `pdftotext -bbox` + `pdftoppm` + Python. Do **not** download heavy packages (`pymupdf`, `docling`, `marker`) if poppler + `lxml`/`PIL`/`numpy` are already installed.
- **Scanned / image-only PDF** (empty `pdftotext`): route to OCR (`tesseract` or vision/OCR pipeline).

## Phase 2: Clarify Ambiguous Scope Before Coding

Confirm only what the user did not specify (skip already-stated preferences):

| Decision | Typical Options |
|---|---|
| Primary use | Obsidian/reading vs AI/RAG/Anki vs faithful archival |
| Content scope | Full book (front matter + index) vs main chapters only |
| Answer Key / Appendix | Original order at end vs merged inline under each unit |
| Images | Extract all into `images/` vs content-only vs skip/placeholder |
| Page footers | Strip footers + hidden `<!-- Page X -->` vs strip completely |
| Markdown dialect | Universal GFM (`<u>`, `> **Tip:**`) vs Obsidian callouts (`> [!tip]`) |
| Index (`~` shorthand) | Expand `~` with headword (`- phrase — Unit N`) vs keep raw `~` |
| Output path | Same folder as PDF vs custom directory/filename |

## Phase 3: Extraction Architecture (Poppler XML Pipeline)

1. **XML + RGB Images in one pass**:
   ```bash
   pdftohtml -xml "<file.pdf>" /tmp/pdf_work/book
   ```
   - Extracts `<text top left width height font>` with `<b>`/`<i>`, font colors, and `<image top left width height src>` with exact coordinates.
   - Automatically converts CMYK images to RGB PNGs. Deduplicate identical same-bbox overlays by `(top, left, width, height, md5)`.
2. **Recover vector underlines (`<u>...</u>`)**:
   - `pdftohtml -xml` drops vector stroke underlines (critical for language exercises & answer keys).
   - Run [scripts/detect_underlines.py](./scripts/detect_underlines.py) — parallel 150-DPI grayscale `pdftoppm` + `pdftotext -bbox` (parsed with `lxml.etree.XMLParser(recover=True)` to survive invalid XML control chars) + pixel-band scan below word baselines.
   - Filter out isolated 1–2 char false positives unless horizontally adjacent (`< 18pt`) to another underlined word on the same line.

## Phase 4: Layout Pitfalls & Proven Rules

| Pitfall | Fix |
|---|---|
| Bold/italic spans split onto separate lines | Group visual lines by vertical midpoint `abs(ymid_a - ymid_b) <= 5.5`, never exact `top`. |
| Space swallowed before `**bold**` (`can** make`) | Keep leading/trailing spaces *outside* `**...**` when serializing nodes; never run greedy regexes across `**` pairs. |
| Side-by-side inset table eats left prose | If `col_starts[0] > 220`, split left prose (`right <= table_left + 12`) from right table cells (`left >= table_left - 5`). |
| Row 1 of multi-column Key fails to split | Strip left-margin exercise numbers (`4.1`, `60.1`) *in-place* on `lines[i]` before running multi-column detection. |
| Single-line examples clump into one paragraph | Merge consecutive lines only when `prev_right` reaches near right margin, previous line lacks `[.?!\])]`, or line is an indented list continuation. |
| Broken ligatures (`fi rst`, `oft en`, `diff icult`) | Normalize `\ufb00`–`\ufb04`, then inspect `\b\w*f[ftil] [a-z]+\b` across the PDF and apply an explicit verified map (never blindly merge `wi-fi and`, `off the`, `left with`). |
| Multi-column Index loses `~` headword or skips letters | Read strictly col-by-col, persist `cur_headword` + italic POS tag across column/page breaks, and advance A–Z headings monotonically (`+1`, or `W -> Y` if `X` absent) with 2-of-3 lookahead confirmation. |
| Section heading color drift (`#295085` vs `#284d86`) | Match headings by `size >= 17` and non-body/non-white color rather than a single exact hex code. |

## Phase 5: Mandatory Verification Before Declaring Done

Never deliver the first pass unchecked. Run BOTH:

1. **Automated audit** via [scripts/audit_markdown.py](./scripts/audit_markdown.py):
   - Expected chapter/unit count and Exercises/Key parity
   - `0` missing image links and `0` unlinked files in `images/`
   - Balanced `<u>`/`</u>` tags, `0` leftover running footers
   - `0` leftover `~` in expanded Index, complete A–Z progression
   - Scan for broken ligatures and `word** word` opening-bold spacing bugs
2. **Visual spot-check** on at least 4 rendered sections (front matter, inset table, underlined exercise + key, multi-column table/captions, index). Fix every defect and re-audit until clean.
