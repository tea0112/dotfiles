---
name: syncing-skills-to-dotfiles
description: Use when creating a new omp managed skill or when the user asks to sync/backup a skill into ~/dotfiles or ~/.agents/skills
x-omp-provenance:
  generator: learn
  created: 2026-12-03T15:13:08.464Z
  updated: 2026-12-03T15:13:08.464Z
  sessions:
    - 01a23c65-455a-76a4-bd5c-66a697338b5f
  projects:
    - /tmp
---

# Syncing skills to dotfiles

## Overview
Single-source skill sync on this machine: skill content lives in `~/dotfiles` (git), runtime directories hold per-skill symlinks, and `installation-scripts/config.sh` restores the symlinks on a new machine.

## Steps

1. **Content home (omp managed skills):** `~/dotfiles/.config/omp/agent/managed-skills/<name>/SKILL.md`. Create or move the skill there, then link it into the runtime:
   ```bash
   ln -s ~/dotfiles/.config/omp/agent/managed-skills/<name> ~/.omp/agent/managed-skills/<name>
   ```
2. **Cross-runtime exposure:** link the SAME content into `~/.agents/skills/<name>` (read by Codex, Copilot CLI, Gemini CLI). omp does not read `~/.agents/skills`, so this cannot create duplicate omp skills.
3. **Restore wiring:** add one `ln -sfn ~/dotfiles/... <target>` line per skill to `~/dotfiles/installation-scripts/config.sh`, in the matching block ("Config omp" or "Global agent skills").
4. **Commit selectively** — the repo usually has unrelated dirty files. Push is manual (remote `tea0112/dotfiles`).

## Verify
- `skill://<name>` resolves through the symlink.
- Re-running the `ln -sfn` lines is idempotent (safe to test).

## Gotchas
- After any `manage_skill` update, check the runtime symlink still points at dotfiles (an update that deletes/recreates the dir breaks it).
- Do NOT add skills to `~/dotfiles/my-opencode-skills/` — stale manual copy, nothing references it.
- Existing precedents: `guided-learning` (content under `.pi/` tree), `movie-dialogue-decoder` (content under `.agents/` tree).
