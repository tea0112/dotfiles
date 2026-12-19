---
name: omp-global-agent-rules
description: "Adding or verifying omp user-global agent rules (~/.omp/agent/AGENTS.md), disabling context-file providers, and checking which context files actually load"
---

# omp global agent rules

How to add, change, or verify omp's user-global agent instructions.

## Where rules live

- User-global context file: `~/.omp/agent/AGENTS.md` (named profile: `~/.omp/profiles/<name>/agent/AGENTS.md`). Loads into every main session and advisor, all projects.
- Task subagents do NOT inherit it. The only context file subagents inherit is the project's `.omp/RULES.md` — put rules helpers must follow there.
- Changes load on the NEXT session (`/new` or restart); running sessions never reload.

## Shadowing gotcha

`~/.omp/agent/AGENTS.md` shadows every other user-level context file (provider priority: native > claude > agents > codex > gemini > opencode > github > agents-md; one user context file survives). Before creating or rewriting it, check `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.agents/AGENTS.md` etc. and merge their content in — otherwise those rules silently stop loading.

## Disable a context-file provider

```sh
omp config set disabledProviders '["claude"]'
```

- Array REPLACES, never merges — include every id you want kept disabled.
- Current state on theo's machine: `["claude"]` → omp ignores `~/.claude/CLAUDE.md` (content already merged into AGENTS.md).
- Disabling the `claude` context provider does not affect `.claude/` skills, commands, or standalone project `CLAUDE.md` files (those use the `agents-md` provider).

## Verify what actually loads

Empirical check (works headless):

```sh
cd /tmp/omp-verify && omp -p "List the exact file paths of every context/instruction file (AGENTS.md, CLAUDE.md, RULES.md or similar) currently loaded into your system prompt. Paths only, one per line."
```

Expect the intended path(s) and nothing else. Authoritative interactive check: `/extensions` → provider tab → Context Files (shows source path, enabled state, and what shadowed what).

## Writing the file

Every line loads every turn — keep it lean. Phrase rules positively (state the target behaviour); a long banned-words list costs context each turn and drags the forbidden patterns into attention. Reference: https://omp.sh/docs/context-files and https://omp.sh/docs/settings.
