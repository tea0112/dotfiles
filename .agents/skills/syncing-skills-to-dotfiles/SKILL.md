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
Single-source skill sync on this machine: ALL global skill content lives in `~/dotfiles/.agents/skills/` (git). Runtimes hold symlinks, and `installation-scripts/config.sh` restores them on a new machine.

## Layout
- Content home: `~/dotfiles/.agents/skills/<name>/SKILL.md` — the ONLY copy of every global skill.
- `~/.agents/skills` → whole-dir symlink to `~/dotfiles/.agents/skills` (read by Codex, Copilot CLI, Gemini CLI).
- `~/.omp/agent/managed-skills/<name>` → per-skill symlink into the content home (omp reads here; omp does not read `~/.agents/skills`, so no duplicates).

## Steps (new skill)
1. Create or move the skill into `~/dotfiles/.agents/skills/<name>/`.
2. Link it into omp:
   ```bash
   ln -s ~/dotfiles/.agents/skills/<name> ~/.omp/agent/managed-skills/<name>
   ```
3. Add one restore line to `~/dotfiles/installation-scripts/config.sh`, "Config omp" block:
   ```bash
   ln -sfn ~/dotfiles/.agents/skills/<name> ~/.omp/agent/managed-skills/<name>
   ```
   `~/.agents/skills` needs no per-skill line — it is a whole-dir symlink.
4. Commit selectively — the repo usually has unrelated dirty files. Push is manual (remote `tea0112/dotfiles`).

## Verify
- `skill://<name>` resolves through the symlink.
- Re-running the `ln -sfn` lines is idempotent (safe to test).

## Gotchas
- After any `manage_skill` update, check the omp symlink still points at dotfiles (an update that deletes/recreates the dir breaks it).
- Do NOT add skills to `~/dotfiles/my-opencode-skills/` — stale manual copy, nothing references it.
- The 39 skill copies moved here on 2026-12-03 are unsorted; several duplicate superpowers plugin names — dedupe is future work.
- `guided-learning` content lives under the `.pi/` tree; `dotfiles/.agents/skills/guided-learning` is a symlink to it.
- Windows (this workstation): `ln -s` fails ("A required privilege is not held by the client"). For a skill DIR use a junction: `powershell -NoProfile -Command "New-Item -ItemType Junction -Path <runtime> -Target <dotfiles>"`. For a single FILE use a hardlink: `ln <dotfiles-file> <runtime-file>` (same volume, edits reflect both ways). `config.sh` `ln -sfn` lines stay for Linux machines.
