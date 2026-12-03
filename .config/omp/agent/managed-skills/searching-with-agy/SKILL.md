---
name: searching-with-agy
description: "Use when omp needs fresh web search results — tìm kiếm, tra cứu, tìm giá, market research, broad website scanning, current prices, versions, or facts — and should delegate the query to the Antigravity CLI (agy) with Gemini 4 Hydrogen Low; prefer over built-in web_search for fresh web lookups"
x-omp-provenance:
  generator: manage_skill
  created: 2026-12-03T14:55:13.032Z
  updated: 2026-12-03T15:02:52.166Z
  sessions:
    - 01a23c6a-0171-771a-b913-d63d904a37f0
    - 01a23c65-455a-76a4-bd5c-66a697338b5f
  projects:
    - /tmp
---

# Searching with agy (Antigravity CLI)

## Overview
`agy` is the Antigravity CLI with Google Search grounding. Print mode (`-p`) runs one prompt non-interactively — use it as a web-search backend when omp needs fresh web info.

## Quick Reference

```bash
agy -p "<search prompt>" --model gemini-4-hydrogen-low
```

- `-p` / `--print` — REQUIRED for one-shot search. Without it, agy opens an interactive TUI and the shell hangs.
- `--model gemini-4-hydrogen-low` — effort is baked into the model id (`-low|-medium|-high|-xhigh`). Do NOT also pass `--effort`. List ids with `agy models`.
- Typical latency: 8–20s per query. Wrap in `timeout 240` for safety.
- `--output-format json` returns one object: parse `.response` (text answer); fields: `status` ("SUCCESS"), `response`, `duration_seconds`, `usage`.
- `agy usage` — remaining quota (weekly + rolling 5-hour windows).

## Prompting
- One topic per call. Ask for source URLs: "Reply with findings + source URLs."
- State the output language explicitly (Vietnamese or English).
- For market/product scans: ask for a compact digest (bullets, prices, links), not prose.
- Keep prompts search-and-answer only. Prompts that ask agy to edit files or run commands stall in print mode on permission prompts.

## Parallel fan-out
Independent queries → run several `agy -p` calls concurrently (separate bash calls or task subagents). Each call is its own conversation; there is no shared context between calls.

## Common Mistakes

| Mistake | Result | Fix |
|---|---|---|
| Omit `-p` | Interactive TUI, shell hangs | Always `-p "..."` |
| `--effort low` with full model id | Redundant/conflicting | Model id already encodes effort |
| Search prompt asking for file/command work | Stalls on permission prompt | Search-and-answer prompts only |
| Single unverified result | Stale or wrong facts | Require source URLs; cross-check critical claims |

## When NOT to use
Questions answerable from local files/codebase, or anything needing agy's file/terminal tools interactively — that is an IDE/agent session, not a print-mode search.
