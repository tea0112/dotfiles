#!/usr/bin/env python3
"""agent-sync — đồng bộ skills & MCP config hai chiều giữa omp và Antigravity CLI.

Python 3.10+ stdlib only. Chạy được trên Linux và Windows/PowerShell.

Subcommands:
  sync [--global] [--project [PATH]] [--all] [--dry-run]
  setup
  doctor
  secretscan (--staged | --file PATH)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field, fields
from pathlib import Path

# Root của dotfiles repo (skill nằm ở <root>/.agents/skills/agent-sync/scripts/).
DOTFILES_ROOT = Path(__file__).resolve().parents[3]

# Module-level HOME: ghi đè được trong test để không đụng HOME thật.
HOME = Path.home()

# Hằng số đường dẫn (tương đối theo HOME / project root)
OMP_GLOBAL_MCP = Path(".omp") / "agent" / "mcp.json"
AGY_GLOBAL_MCP = Path(".gemini") / "config" / "mcp_config.json"
OMP_PROJECT_MCP = Path(".omp") / "mcp.json"
AGY_PROJECT_MCP = Path(".agents") / "mcp_config.json"
OMP_PROJECT_SKILLS = Path(".omp") / "skills"
AGY_PROJECT_SKILLS = Path(".agents") / "skills"
AGY_SKILLS_MANIFEST = Path(".gemini") / "config" / "skills.json"
PROJECT_MARKERS = (".git",)

KNOWN_TRANSPORTS = ("stdio", "http", "sse")

# ============================================================================
# CANONICAL MODEL
# ============================================================================


@dataclass
class Entry:
    name: str
    transport: str                 # "stdio" | "http" | "sse"
    command: str | None = None     # stdio
    args: list[str] = field(default_factory=list)   # stdio
    env: dict[str, str] = field(default_factory=dict)  # stdio
    cwd: str | None = None         # stdio
    url: str | None = None         # http/sse
    headers: dict[str, str] = field(default_factory=dict)  # http
    oauth: dict | None = None      # cả hai
    enabled: bool = True           # cả hai
    timeout_ms: int | None = None  # cả hai
    omp_extra: dict = field(default_factory=dict)  # field omp không map sang agy
    agy_extra: dict = field(default_factory=dict)  # field agy không map sang omp


def canonical_equal(a: Entry, b: Entry) -> bool:
    """So sánh mọi field trừ name; dict/list so bằng ==."""
    for f in fields(Entry):
        if f.name == "name":
            continue
        if getattr(a, f.name) != getattr(b, f.name):
            return False
    return True


# ---- omp -> canonical -------------------------------------------------------

def omp_entry_to_canonical(name: str, raw: dict) -> tuple[Entry, list[str]]:
    warnings: list[str] = []
    known = {"command", "args", "env", "cwd", "url", "type", "enabled",
             "timeout", "headers", "oauth"}
    transport = "stdio"
    command = raw.get("command")
    url = raw.get("url")
    if command is not None:
        if url is not None:
            warnings.append(
                f"omp[{name}]: có cả 'command' lẫn 'url' (trái spec omp) — ưu tiên command")
        transport = "stdio"
    elif url is not None:
        transport = raw.get("type", "http")  # quy ước omp: url không type => http
    else:
        transport = "unknown"
        warnings.append(f"omp[{name}]: entry không có command/url — giữ nguyên qua omp_extra")

    enabled = raw.get("enabled", True)
    timeout_ms = raw.get("timeout")
    if timeout_ms is not None and not isinstance(timeout_ms, int):
        warnings.append(f"omp[{name}]: timeout không phải int — bỏ qua")
        timeout_ms = None

    omp_extra = {k: v for k, v in raw.items() if k not in known}
    if "instructions" in raw:  # omp-only, không map sang agy
        omp_extra["instructions"] = raw["instructions"]
    entry = Entry(
        name=name,
        transport=transport,
        command=command,
        args=list(raw.get("args", [])),
        env=dict(raw.get("env", {})),
        cwd=raw.get("cwd"),
        url=url,
        headers=dict(raw.get("headers", {})),
        oauth=raw.get("oauth"),
        enabled=enabled,
        timeout_ms=timeout_ms,
        omp_extra=omp_extra,
    )
    return entry, warnings


def canonical_to_omp(e: Entry) -> dict:
    out: dict = {}
    if e.transport == "stdio":
        out["command"] = e.command
        if e.args:
            out["args"] = list(e.args)
        if e.env:
            out["env"] = dict(e.env)
        if e.cwd is not None:
            out["cwd"] = e.cwd
    elif e.transport in ("http", "sse"):
        out["url"] = e.url
        if e.transport == "sse":
            out["type"] = "sse"
    if e.headers:
        out["headers"] = dict(e.headers)
    if e.oauth is not None:
        out["oauth"] = e.oauth
    if not e.enabled:
        out["enabled"] = False
    if e.timeout_ms is not None:
        out["timeout"] = e.timeout_ms
    out.update(e.omp_extra)
    return out


# ---- agy -> canonical -------------------------------------------------------

def agy_entry_to_canonical(name: str, raw: dict) -> tuple[Entry, list[str]]:
    warnings: list[str] = []
    known = {"command", "args", "env", "cwd", "url", "serverUrl", "disabled",
             "timeoutSeconds", "headers", "oauth"}
    url = raw.get("serverUrl", raw.get("url"))
    command = raw.get("command")
    if url is not None:
        transport = "http"
    elif command is not None:
        transport = "stdio"
    else:
        transport = "unknown"
        warnings.append(f"agy[{name}]: entry không có serverUrl/command — giữ nguyên qua agy_extra")

    enabled = not raw.get("disabled", False)  # agy thiếu disabled => enabled

    timeout_ms = None
    if "timeoutSeconds" in raw:
        ts = raw["timeoutSeconds"]
        if isinstance(ts, (int, float)) and ts > 0:
            timeout_ms = int(ts * 1000)
        else:
            warnings.append(
                f"agy[{name}]: timeout off (<=0) không map ngược được sang omp")

    agy_extra = {k: v for k, v in raw.items() if k not in known}
    entry = Entry(
        name=name,
        transport=transport,
        command=command,
        args=list(raw.get("args", [])),
        env=dict(raw.get("env", {})),
        cwd=raw.get("cwd"),
        url=url,
        headers=dict(raw.get("headers", {})),
        oauth=raw.get("oauth"),
        enabled=enabled,
        timeout_ms=timeout_ms,
        agy_extra=agy_extra,
    )
    return entry, warnings


def canonical_to_agy(e: Entry) -> dict:
    out: dict = {}
    if e.transport == "stdio":
        out["command"] = e.command
        if e.args:
            out["args"] = list(e.args)
        if e.env:
            out["env"] = dict(e.env)
        if e.cwd is not None:
            out["cwd"] = e.cwd
    elif e.transport == "http":
        out["serverUrl"] = e.url
    out["disabled"] = not e.enabled  # agy CLI luôn ghi disabled
    if e.headers:
        out["headers"] = dict(e.headers)
    if e.oauth is not None:
        out["oauth"] = e.oauth
    if e.timeout_ms is not None:
        out["timeoutSeconds"] = e.timeout_ms // 1000
    out.update(e.agy_extra)
    return out


# ============================================================================
# STATE
# ============================================================================

def state_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) if base else HOME / ".local" / "state"
    d = root / "agent-sync"
    d.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        d.chmod(0o700)
    return d


def project_state_path(root: Path) -> Path:
    key = hashlib.sha1(str(root.resolve()).encode("utf-8")).hexdigest()
    return state_dir() / (key + ".json")


def load_state(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        print(f"WARNING: state file hỏng, bỏ qua: {path}", file=sys.stderr)
        return None


def save_state(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


# ============================================================================
# MERGE (3-way per-server: omp-now / agy-now / snapshot)
# ============================================================================

@dataclass
class MergeResult:
    omp_out: dict                 # JSON sẵn ghi, gồm "mcpServers"
    agy_out: dict
    conflicts: list[dict]         # [{name, omp, agy, snap, kind}]
    warnings: list[str]
    changed: bool                 # True nếu cần ghi ít nhất một file
    snap: dict                    # canonical dict sau merge (entries)


def _entry_to_snap_dict(e: Entry) -> dict:
    return {
        "transport": e.transport,
        "command": e.command,
        "args": list(e.args),
        "env": dict(e.env),
        "cwd": e.cwd,
        "url": e.url,
        "headers": dict(e.headers),
        "oauth": e.oauth,
        "enabled": e.enabled,
        "timeout_ms": e.timeout_ms,
        "omp_extra": dict(e.omp_extra),
        "agy_extra": dict(e.agy_extra),
    }


def _snap_dict_to_entry(name: str, d: dict) -> Entry:
    return Entry(name=name, **{k: v for k, v in d.items() if k in
                 {f.name for f in fields(Entry)} - {"name"}})


def merge_mcp(omp_cfg: dict, agy_cfg: dict, snap: dict | None) -> MergeResult:
    """Merge 3-way per-server. Đơn vị so sánh là canonical; field mà một bên
    không biểu diễn được (omp_extra chỉ ở omp, agy_extra chỉ ở agy) lấy từ
    snapshot khi so sánh phía bên kia — không sinh conflict ảo."""
    warnings: list[str] = []
    omp_now: dict[str, Entry] = {}
    agy_now: dict[str, Entry] = {}
    for name, raw in (omp_cfg.get("mcpServers") or {}).items():
        omp_now[name], ws = omp_entry_to_canonical(name, raw)
        warnings.extend(ws)
    for name, raw in (agy_cfg.get("mcpServers") or {}).items():
        agy_now[name], ws = agy_entry_to_canonical(name, raw)
        warnings.extend(ws)
    snap_entries: dict[str, Entry] = {}
    if snap:
        for name, d in (snap.get("entries") or {}).items():
            snap_entries[name] = _snap_dict_to_entry(name, d)

    def replace(e: Entry, **kw) -> Entry:
        d = _entry_to_snap_dict(e)
        d.update(kw)
        return Entry(name=e.name, **d)

    def eq_snap(e: Entry, s: Entry, side: str) -> bool:
        """So e với snapshot: field không biểu diễn được ở `side` lấy từ s."""
        if side == "omp":
            return canonical_equal(e, replace(s, agy_extra=s.agy_extra))
        return canonical_equal(e, replace(s, omp_extra=s.omp_extra))

    def first_sync_equal(o: Entry, a: Entry) -> bool:
        """Lần đầu (chưa snapshot): mỗi bên là chủ sở hữu field riêng của
        mình — bù extra của bên này cho bên kia rồi so."""
        return canonical_equal(replace(o, agy_extra=a.agy_extra),
                               replace(a, omp_extra=o.omp_extra))

    result: dict[str, Entry] = {}
    conflicts: list[dict] = []
    new_snap: dict[str, Entry] = {}
    keep_omp: dict[str, Entry] = {}
    keep_agy: dict[str, Entry] = {}

    def conflict(name, kind, o, a, s):
        conflicts.append({
            "name": name, "kind": kind,
            "omp": _entry_to_snap_dict(o) if o is not None else None,
            "agy": _entry_to_snap_dict(a) if a is not None else None,
            "snap": _entry_to_snap_dict(s) if s is not None else None,
        })

    names = sorted(set(omp_now) | set(agy_now) | set(snap_entries))
    for name in names:
        o = omp_now.get(name)
        a = agy_now.get(name)
        s = snap_entries.get(name)
        if s is None:
            # ---- lần đầu sync (chưa có snapshot) ----
            if o is not None and a is not None:
                if first_sync_equal(o, a):
                    result[name] = replace(o, agy_extra=a.agy_extra)
                    new_snap[name] = result[name]
                else:
                    conflict(name, "first-sync", o, a, None)
                    keep_omp[name] = o
                    keep_agy[name] = a
            elif o is not None:
                result[name] = o
                new_snap[name] = o
            elif a is not None:
                result[name] = a
                new_snap[name] = a
            continue

        # ---- đã có snapshot ----
        if o is None and a is None:
            continue  # xóa ở cả hai -> bỏ khỏi snapshot
        if o is None:
            # omp đã xóa
            if s.transport == "sse":
                # sse là omp-only: agy vốn không có; tôn trọng xóa của omp
                continue
            if eq_snap(a, s, "agy"):
                continue  # propagate-delete: xóa khỏi agy
            conflict(name, "delete-vs-modify", None, a, s)
            keep_agy[name] = a
            new_snap[name] = s
            continue
        if a is None:
            if s.transport == "sse" and eq_snap(o, s, "omp"):
                result[name] = o  # sse omp-only: agy không có là bình thường
                new_snap[name] = o
                continue
            if eq_snap(o, s, "omp"):
                continue  # agy đã xóa, propagate-delete khỏi omp
            conflict(name, "delete-vs-modify", o, None, s)
            keep_omp[name] = o
            new_snap[name] = s
            continue
        # cả hai còn
        o_eq_s = eq_snap(o, s, "omp")
        a_eq_s = eq_snap(a, s, "agy")
        if o_eq_s and a_eq_s:
            result[name] = replace(o, agy_extra=s.agy_extra)
            new_snap[name] = result[name]
        elif o_eq_s and not a_eq_s:
            result[name] = replace(a, omp_extra=s.omp_extra)  # agy thắng
            new_snap[name] = result[name]
        elif not o_eq_s and a_eq_s:
            result[name] = replace(o, agy_extra=s.agy_extra)  # omp thắng
            new_snap[name] = result[name]
        else:
            if canonical_equal(replace(o, agy_extra=a.agy_extra),
                               replace(a, omp_extra=o.omp_extra)):
                result[name] = replace(o, agy_extra=a.agy_extra)  # hội tụ
                new_snap[name] = result[name]
            else:
                conflict(name, "both-changed", o, a, s)
                keep_omp[name] = o
                keep_agy[name] = a
                new_snap[name] = s

    # sse: chỉ ghi omp; agy không nhận
    sse_warned: set[str] = set()
    for name, e in result.items():
        if e.transport == "sse" and name not in sse_warned:
            warnings.append(f"[{name}]: transport sse không hỗ trợ trên agy — chỉ giữ ở omp")
            sse_warned.add(name)
    for name in keep_omp:
        if keep_omp[name].transport == "sse" and name not in sse_warned:
            warnings.append(f"[{name}]: transport sse không hỗ trợ trên agy — chỉ giữ ở omp")
            sse_warned.add(name)

    omp_servers = {n: canonical_to_omp(e) for n, e in sorted(result.items())}
    omp_servers.update({n: canonical_to_omp(e) for n, e in sorted(keep_omp.items())})
    agy_servers = {n: canonical_to_agy(e) for n, e in sorted(result.items())
                   if e.transport != "sse"}
    agy_servers.update({n: canonical_to_agy(e) for n, e in sorted(keep_agy.items())})

    omp_out = dict(omp_cfg)
    omp_out["mcpServers"] = omp_servers
    agy_out = dict(agy_cfg)
    agy_out["mcpServers"] = agy_servers

    snap_out = {"entries": {n: _entry_to_snap_dict(e) for n, e in sorted(new_snap.items())}}
    # so sánh changed trên bản normalize (cfg thiếu key "mcpServers" == rỗng)
    omp_norm = dict(omp_cfg, mcpServers=omp_cfg.get("mcpServers") or {})
    agy_norm = dict(agy_cfg, mcpServers=agy_cfg.get("mcpServers") or {})
    changed = (omp_out != omp_norm) or (agy_out != agy_norm)
    return MergeResult(omp_out=omp_out, agy_out=agy_out, conflicts=conflicts,
                       warnings=warnings, changed=changed, snap=snap_out)


# ============================================================================
# SKILLS (project: .omp/skills <-> .agents/skills)
# ============================================================================

@dataclass
class SkillResult:
    copies: list[tuple[str, str]]     # [(skill, "omp->agy" | "agy->omp")]
    conflicts: list[dict]             # [{name, omp_hash, agy_hash, snap_hash}]
    warnings: list[str]
    snapshot: dict[str, str]          # hash cuối để lưu state
    changed: bool


def folder_hash(path: Path) -> str:
    """sha256 của cây thư mục: sort relative posix path, băm path + \\0 + nội dung."""
    h = hashlib.sha256()
    files = sorted((p for p in path.rglob("*") if p.is_file()),
                   key=lambda p: p.relative_to(path).as_posix())
    for f in files:
        rel = f.relative_to(path).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(f.read_bytes())
    return h.hexdigest()


def _skill_hashes(skills_dir: Path | None, warnings: list[str], side: str) -> dict[str, str]:
    out: dict[str, str] = {}
    if skills_dir is None or not skills_dir.is_dir():
        return out
    for child in sorted(skills_dir.iterdir()):
        if not child.is_dir():
            continue
        if not (child / "SKILL.md").is_file():
            warnings.append(f"{side}: folder skill '{child.name}' thiếu SKILL.md — bỏ qua")
            continue
        out[child.name] = folder_hash(child)
    return out


def _rm_rf(p: Path) -> None:
    if p.is_dir():
        shutil.rmtree(p)
    elif p.exists():
        p.unlink()


def _copy_skill(src: Path, dst: Path, dry_run: bool) -> None:
    if dry_run:
        return
    _rm_rf(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst)


def sync_skills(omp_dir: Path | None, agy_dir: Path | None,
                snap_hashes: dict[str, str], dry_run: bool) -> SkillResult:
    warnings: list[str] = []
    omp_h = _skill_hashes(omp_dir, warnings, "omp")
    agy_h = _skill_hashes(agy_dir, warnings, "agy")
    copies: list[tuple[str, str]] = []
    conflicts: list[dict] = []
    snapshot: dict[str, str] = {}
    touched = False

    for name in sorted(set(omp_h) | set(agy_h) | set(snap_hashes)):
        o = omp_h.get(name)
        a = agy_h.get(name)
        s = snap_hashes.get(name)
        if o is None and a is None:
            continue  # xóa ở cả hai
        if s is None:
            if o is not None and a is not None:
                if o == a:
                    snapshot[name] = o
                else:
                    conflicts.append({"name": name, "omp_hash": o,
                                      "agy_hash": a, "snap_hash": None})
            elif o is not None:
                _copy_skill(omp_dir / name, agy_dir / name, dry_run)
                copies.append((name, "omp->agy"))
                snapshot[name] = o
                touched = True
            else:
                _copy_skill(agy_dir / name, omp_dir / name, dry_run)
                copies.append((name, "agy->omp"))
                snapshot[name] = a
                touched = True
            continue
        # đã có snapshot
        if o is None and a is None:
            continue
        if o is None:
            if a == s:
                if not dry_run:
                    _rm_rf(agy_dir / name)  # propagate-delete
                touched = True
            else:
                conflicts.append({"name": name, "omp_hash": None,
                                  "agy_hash": a, "snap_hash": s})
                snapshot[name] = s
            continue
        if a is None:
            if o == s:
                if not dry_run:
                    _rm_rf(omp_dir / name)  # propagate-delete
                touched = True
            else:
                conflicts.append({"name": name, "omp_hash": o,
                                  "agy_hash": None, "snap_hash": s})
                snapshot[name] = s
            continue
        o_eq = (o == s)
        a_eq = (a == s)
        if o_eq and a_eq:
            snapshot[name] = o
        elif o_eq and not a_eq:
            _copy_skill(agy_dir / name, omp_dir / name, dry_run)
            copies.append((name, "agy->omp"))
            snapshot[name] = a
            touched = True
        elif not o_eq and a_eq:
            _copy_skill(omp_dir / name, agy_dir / name, dry_run)
            copies.append((name, "omp->agy"))
            snapshot[name] = o
            touched = True
        elif o == a:  # hội tụ
            snapshot[name] = o
        else:
            conflicts.append({"name": name, "omp_hash": o,
                              "agy_hash": a, "snap_hash": s})
            snapshot[name] = s

    return SkillResult(copies=copies, conflicts=conflicts, warnings=warnings,
                       snapshot=snapshot, changed=touched)


# ============================================================================
# CLI
# ============================================================================

_PROJECT_MARKERS = (".git", OMP_PROJECT_MCP, AGY_PROJECT_MCP,
                    OMP_PROJECT_SKILLS, AGY_PROJECT_SKILLS)


# ============================================================================
# SECRET SCAN (chặn secret trước khi commit/push dotfiles)
# ============================================================================

# Cặp (tên pattern, regex). Đủ để bắt cao, chấp nhận miss trường hợp quái.
# KHÔNG đưa generic hex/base64 dài vào (false positive với git sha/hash).
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("jwt", re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.")),
    ("github_token", re.compile(r"gh[posur]_[A-Za-z0-9]{20,}")),
    ("github_pat_token", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("openai_key", re.compile(r"sk-[A-Za-z0-9_-]{20,}")),
    ("anthropic_key", re.compile(r"sk-ant-")),  # SECRETSCAN-FIXTURE (định nghĩa pattern tự trúng)
    ("slack_token", re.compile(r"xox[bpars]-")),
    ("aws_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("pem_private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer", re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/-]{20,}={0,2}")),
    # Gán key=value: class giá trị gồm cả '_' và '-' — secret thật (base64url,
    # identifier) thường chứa ký tự này. Fixture placeholder an toàn phải đặt
    # tên biến ngoài keyword list, đừng đá '_' khỏi class cho khớp fixture.
    ("secret_assignment", re.compile(
        r"(?i)\b(api[_-]?key|secret|token|password|passwd|pwd|auth)\b"
        r"\s*[:=]\s*[\"']?[A-Za-z0-9+/=._-]{16,}")),
]


@dataclass
class SecretHit:
    pattern: str
    line_no: int      # 1-based
    excerpt: str      # tối đa 80 ký tự — không in full match để tránh log secret


# Dòng chứa marker này bị scanner bỏ qua — chỉ dùng cho fixture GIẢ trong
# test (chuỗi cố tình giống key để bắt regex). Không phải lỗ hổng bảo mật
# cho dữ liệu thật: file config MCP không bao giờ mang marker này.
SECRETSCAN_FIXTURE_MARKER = "SECRETSCAN-FIXTURE"


def scan_secrets(text: str) -> list[SecretHit]:
    """Quét từng dòng của `text`, trả về mọi match của mọi pattern."""
    hits: list[SecretHit] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        if SECRETSCAN_FIXTURE_MARKER in line:
            continue
        stripped = line.strip()[:80]
        for name, rx in SECRET_PATTERNS:
            if rx.search(line):
                hits.append(SecretHit(pattern=name, line_no=line_no,
                                      excerpt=stripped))
    return hits


def _print_secret_hits(hits: list[SecretHit], where: str) -> None:
    for h in hits:
        print(f"SECRET [{h.pattern}] {where} line {h.line_no}: {h.excerpt}")


def run_secretscan(staged: bool = False, file: Path | None = None,
                   root: Path | None = None) -> int:
    """secretscan --staged | --file PATH.

    Exit 0 = sạch, 1 = có match, 2 = không chạy được (git lỗi / file thiếu).
    """
    if staged:
        root = (root or DOTFILES_ROOT).resolve()
        try:
            proc = subprocess.run(
                ["git", "-C", str(root), "diff", "--cached", "-U0"],
                capture_output=True, text=True)
        except OSError as e:
            print(f"ERROR: không chạy được git: {e}", file=sys.stderr)
            return 2
        if proc.returncode != 0:
            print(f"ERROR: git diff --cached thất bại ở {root}:\n{proc.stderr}",
                  file=sys.stderr)
            return 2
        # Chỉ dòng added ('+' nhưng không phải '+++ b/...').
        added = "\n".join(
            l[1:] for l in proc.stdout.splitlines()
            if l.startswith("+") and not l.startswith("+++"))
        hits = scan_secrets(added)
        where = "staged diff"
    else:
        path = Path(file) if file else None
        if path is None or not path.is_file():
            print(f"ERROR: file không tồn tại: {path}", file=sys.stderr)
            return 2
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            print(f"ERROR: không đọc được {path}: {e}", file=sys.stderr)
            return 2
        hits = scan_secrets(text)
        where = str(path)

    if hits:
        _print_secret_hits(hits, where)
        print(f"FAILED: {len(hits)} match — KHÔNG commit KHÔNG push.")
        return 1
    print("OK: không thấy secret ({}).".format(
        "staged diff" if staged else where))
    return 0


def find_project_root(start: Path) -> Path | None:
    """Đi từ start lên tới /: dir đầu tiên chứa marker project."""
    cur = start.resolve()
    while True:
        for m in _PROJECT_MARKERS:
            if (cur / m).exists():
                return cur
        if cur.parent == cur:
            return None
        cur = cur.parent


def _load_json(path: Path, label: str) -> dict | None:
    """Trả {} nếu file thiếu; None (fatal) nếu JSON hỏng."""
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        print(f"ERROR: JSON hỏng ở {label} ({path}): {exc}", file=sys.stderr)
        return None


def _dump_json(cfg: dict) -> str:
    return json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"


def _server_names(cfg: dict) -> dict[str, dict]:
    return cfg.get("mcpServers") or {}


def _print_mcp_diff(label: str, before: dict, after: dict) -> None:
    b, a = _server_names(before), _server_names(after)
    for name in sorted(set(b) | set(a)):
        if name not in b:
            print(f"  {label}: +{name}")
        elif name not in a:
            print(f"  {label}: -{name}")
        elif b[name] != a[name]:
            print(f"  {label}: ~{name} (modified)")


def _print_conflicts(conflicts: list[dict]) -> None:
    for c in conflicts:
        print(f"\nCONFLICT [{c['kind']}] server '{c['name']}' — KHÔNG ghi server này:")
        print(f"  omp      : {json.dumps(c['omp'], ensure_ascii=False)}")
        print(f"  agy      : {json.dumps(c['agy'], ensure_ascii=False)}")
        print(f"  snapshot : {json.dumps(c['snap'], ensure_ascii=False)}")
        print("  -> sửa một trong hai file rồi chạy lại sync.")


def _sync_mcp_pair(label: str, omp_path: Path, agy_path: Path,
                   state_path: Path, dry_run: bool,
                   old_state: dict | None) -> tuple[int, dict | None, dict]:
    """Returns (exit_code, new_state, merge_result.snap)."""
    omp_cfg = _load_json(omp_path, f"{label} omp")
    agy_cfg = _load_json(agy_path, f"{label} agy")
    if omp_cfg is None or agy_cfg is None:
        return 2, old_state, {"entries": {}}
    snap = old_state.get("entries") if old_state else None
    snap_arg = {"entries": snap} if snap is not None else None
    r = merge_mcp(omp_cfg, agy_cfg, snap_arg)
    for w in r.warnings:
        print(f"  WARNING {label}: {w}")
    _print_mcp_diff(f"{label} omp", omp_cfg, r.omp_out)
    _print_mcp_diff(f"{label} agy", agy_cfg, r.agy_out)
    if r.conflicts:
        _print_conflicts(r.conflicts)
    if dry_run:
        return (1 if r.conflicts else 0), old_state, r.snap
    if r.changed:
        omp_path.parent.mkdir(parents=True, exist_ok=True)
        agy_path.parent.mkdir(parents=True, exist_ok=True)
        omp_path.write_text(_dump_json(r.omp_out), encoding="utf-8")
        agy_path.write_text(_dump_json(r.agy_out), encoding="utf-8")
    new_state = dict(old_state) if old_state else {"skills": {}}
    new_state["entries"] = r.snap["entries"]
    if not (r.conflicts and old_state is None and not r.changed):
        # gồm cả case khởi tạo state khi hai bên trống
        save_state(state_path, new_state)
    return (1 if r.conflicts else 0), new_state, r.snap


def _sync_skills_pair(label: str, omp_dir: Path, agy_dir: Path,
                      state_path: Path, dry_run: bool,
                      old_state: dict | None) -> tuple[int, dict]:
    snap_hashes = (old_state or {}).get("skills") or {}
    sr = sync_skills(omp_dir, agy_dir, snap_hashes, dry_run)
    for w in sr.warnings:
        print(f"  WARNING {label}: {w}")
    for name, direction in sr.copies:
        print(f"  {label} skills: +{name} {direction}")
    for c in sr.conflicts:
        print(f"\nCONFLICT [skills-{c['name']}] — KHÔNG copy:")
        print(f"  omp hash      : {c['omp_hash']}")
        print(f"  agy hash      : {c['agy_hash']}")
        print(f"  snapshot hash : {c['snap_hash']}")
        print("  -> sửa một trong hai bên rồi chạy lại sync.")
    if not dry_run:
        new_state = dict(old_state) if old_state else {"entries": {}}
        new_state["skills"] = sr.snapshot
        save_state(state_path, new_state)
    return (1 if sr.conflicts else 0), sr.snapshot


def _run_project_sync(root: Path, dry_run: bool) -> int:
    print(f"Project: {root}")
    state_path = project_state_path(root)
    old_state = load_state(state_path)
    rc, state, _ = _sync_mcp_pair("project", root / OMP_PROJECT_MCP,
                                  root / AGY_PROJECT_MCP, state_path,
                                  dry_run, old_state)
    rc_skills, _ = _sync_skills_pair("project", root / OMP_PROJECT_SKILLS,
                                     root / AGY_PROJECT_SKILLS, state_path,
                                     dry_run, state)
    return max(rc, rc_skills)


def run_sync(global_: bool, project: Path | None, dry_run: bool) -> int:
    rc = 0
    mode = "DRY-RUN" if dry_run else "SYNC"
    if global_:
        print(f"== Global MCP ({mode}) ==")
        state_path = state_dir() / "global.json"
        old_state = load_state(state_path)
        rrc, _, _ = _sync_mcp_pair("global", HOME / OMP_GLOBAL_MCP,
                                   HOME / AGY_GLOBAL_MCP, state_path,
                                   dry_run, old_state)
        rc = max(rc, rrc)
        if not dry_run and rc == 0:
            print("  OK")
    if project is not None:
        rrc = _run_project_sync(project, dry_run)
        rc = max(rc, rrc)
        if not dry_run and rc == 0:
            print("  OK")
    return rc


def _skills_home() -> Path:
    return Path(__file__).resolve().parents[2]


def run_setup() -> int:
    skills_home = _skills_home()
    if not skills_home.is_dir() or not any(
            (d / "SKILL.md").is_file() for d in skills_home.iterdir() if d.is_dir()):
        print(f"ERROR: skills home không hợp lệ: {skills_home}", file=sys.stderr)
        return 1
    print(f"Skills home: {skills_home}")

    # agy: manifest ~/.gemini/config/skills.json
    manifest = HOME / AGY_SKILLS_MANIFEST
    entries: list = []
    if manifest.is_file():
        try:
            entries = json.loads(manifest.read_text(encoding="utf-8")).get("entries", [])
        except (json.JSONDecodeError, OSError):
            entries = []
    if any(e.get("path") == str(skills_home) for e in entries):
        print(f"agy manifest đã trỏ tới skills home: {manifest}")
    else:
        entries = [e for e in entries if e.get("path") != str(skills_home)]
        entries.append({"path": str(skills_home)})
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({"entries": entries}, indent=2,
                                       ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Đã ghi agy skills manifest: {manifest}")

    # omp side
    omp_skills = HOME / ".agents" / "skills"
    if omp_skills.is_symlink() and omp_skills.resolve() == skills_home:
        print(f"omp: {omp_skills} đã là symlink tới skills home — bỏ qua")
    elif omp_skills.exists():
        print(f"omp: {omp_skills} tồn tại nhưng không phải symlink — cần thêm "
              f"vào setting skills.customDirectories")
        cmd = ["omp", "config", "set", "skills.customDirectories",
               json.dumps([str(skills_home)])]
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            print("omp: đã set skills.customDirectories")
        except Exception as exc:
            print(f"WARNING: không chạy được lệnh omp config ({exc}); chạy tay:")
            print(f"  {' '.join(cmd)}")
    else:
        cmd = ["omp", "config", "set", "skills.customDirectories",
               json.dumps([str(skills_home)])]
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            print("omp: đã set skills.customDirectories")
        except Exception as exc:
            print(f"NOTE: {omp_skills} chưa tồn tại. Trên Linux nên symlink:")
            print(f"  ln -s {skills_home} {omp_skills}")
            print("hoặc thêm vào omp settings bằng lệnh:")
            print(f"  {' '.join(cmd)}")
    return 0


def _describe_cfg(label: str, path: Path) -> int:
    cfg = _load_json(path, label)
    if cfg is None:
        return 2
    servers = _server_names(cfg)
    print(f"{label}: {path} — {len(servers)} server")
    for name in sorted(servers):
        print(f"  - {name}")
    return 0


def run_doctor() -> int:
    rc = 0
    print("== doctor ==")
    omp_g = HOME / OMP_GLOBAL_MCP
    agy_g = HOME / AGY_GLOBAL_MCP
    if _describe_cfg("omp global", omp_g) == 2:
        rc = 2
    if _describe_cfg("agy global", agy_g) == 2:
        rc = 2
    # sse servers ở omp
    omp_cfg = _load_json(omp_g, "omp global")
    if omp_cfg is not None:
        for name, raw in _server_names(omp_cfg).items():
            if raw.get("type") == "sse":
                print(f"  WARNING: server '{name}' là sse — không hỗ trợ trên agy")
    state = load_state(state_dir() / "global.json")
    if state is None:
        print("  WARNING: global state chưa có — chưa sync lần nào")

    root = find_project_root(Path.cwd())
    if root is not None:
        print(f"Project: {root}")
        if _describe_cfg("omp project", root / OMP_PROJECT_MCP) == 2:
            rc = 2
        if _describe_cfg("agy project", root / AGY_PROJECT_MCP) == 2:
            rc = 2
        pstate = load_state(project_state_path(root))
        if pstate is None:
            print("  WARNING: project state chưa có — chưa sync lần nào")
        for side, d in (("omp", root / OMP_PROJECT_SKILLS),
                        ("agy", root / AGY_PROJECT_SKILLS)):
            if d.is_dir():
                skills = [c.name for c in sorted(d.iterdir())
                          if c.is_dir() and (c / "SKILL.md").is_file()]
                print(f"  skills {side}: {', '.join(skills) if skills else '(rỗng)'}")
        # .gitignore coverage cho .agents/mcp_config.json
        proj_agy = root / AGY_PROJECT_MCP
        if proj_agy.is_file():
            gi = root / ".gitignore"
            covered = gi.is_file() and "mcp_config.json" in gi.read_text(
                encoding="utf-8", errors="replace")
            if not covered:
                print(f"  WARNING: {AGY_PROJECT_MCP} chưa được .gitignore phủ "
                      f"(file máy-cục bộ, không nên commit)")
    else:
        print("Project: không tìm thấy (không có marker từ cwd trở lên)")
    return rc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sync-mcp.py",
        description="Đồng bộ skills & MCP config hai chiều giữa omp và Antigravity CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sync = sub.add_parser("sync", help="sync MCP (+ project skills)")
    p_sync.add_argument("--global", dest="global_", action="store_true",
                        help="chỉ sync global")
    p_sync.add_argument("--project", dest="project", nargs="?", const="",
                        default=None, metavar="PATH",
                        help="chỉ sync project (mặc định: cwd)")
    p_sync.add_argument("--all", dest="all", action="store_true",
                        help="global + project (auto-discovery)")
    p_sync.add_argument("--dry-run", dest="dry_run", action="store_true",
                        help="in diff sẽ ghi, không ghi gì")

    sub.add_parser("setup", help="nối global wiring (agy skills.json manifest + omp)")
    sub.add_parser("doctor", help="soi hiện trạng config/state")
    p_scan = sub.add_parser(
        "secretscan",
        help="quét secret trong staged diff (--staged) hoặc file (--file)")
    g = p_scan.add_mutually_exclusive_group(required=True)
    g.add_argument("--staged", action="store_true",
                   help="quét các dòng added của `git diff --cached -U0`")
    g.add_argument("--file", metavar="PATH",
                   help="quét nguyên nội dung file")
    p_scan.add_argument("--root", metavar="PATH", default=None,
                        help="override repo root cho --staged "
                             "(mặc định: dotfiles root; dùng cho test/demo)")

    args = parser.parse_args(argv)
    if args.cmd == "setup":
        return run_setup()
    if args.cmd == "doctor":
        return run_doctor()
    if args.cmd == "secretscan":
        return run_secretscan(staged=args.staged,
                              file=Path(args.file) if args.file else None,
                              root=Path(args.root) if args.root else None)

    # sync
    if args.project is not None:
        project = Path(args.project).resolve() if args.project else Path.cwd().resolve()
        return run_sync(global_=False, project=project, dry_run=args.dry_run)
    project = find_project_root(Path.cwd()) if (args.all or not args.global_) else None
    if not args.global_ and not args.all and project is None:
        print("NOTE: không thấy project marker từ cwd — chỉ sync global")
    return run_sync(global_=True, project=project, dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
