"""Unit tests cho sync_mcp.py (skill agent-sync).

Chạy: python3 -m unittest test_sync_mcp -v  (từ thư mục scripts/)
Tests KHÔNG đụng HOME thật: mọi đường dẫn qua tmp dir, module-level
HOME / env LOCALAPPDATA được ghi đè trong setUp.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sync_mcp as sm


class TempHomeTest(unittest.TestCase):
    """Base: HOME trỏ vào tmp, LOCALAPPDATA trỏ vào tmp (không đụng HOME thật)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._old_home = sm.HOME
        sm.HOME = self.tmp / "home"
        sm.HOME.mkdir()
        self._old_lad = os.environ.get("LOCALAPPDATA")
        os.environ["LOCALAPPDATA"] = str(self.tmp / "lad")

    def tearDown(self):
        sm.HOME = self._old_home
        if self._old_lad is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = self._old_lad
        self._tmp.cleanup()


# ---------------------------------------------------------------------------
# Task 1: canonical model + field mapping
# ---------------------------------------------------------------------------

class TestCanonicalRoundtrip(TempHomeTest):
    def test_a_stdio_roundtrip(self):
        omp_raw = {"command": "npx", "args": ["-y", "foo"], "env": {"A": "1"},
                   "cwd": "/tmp"}
        e, warns = sm.omp_entry_to_canonical("fs", omp_raw)
        self.assertEqual(warns, [])
        agy_dict = sm.canonical_to_agy(e)
        e2, _ = sm.agy_entry_to_canonical("fs", agy_dict)
        self.assertTrue(sm.canonical_equal(e, e2))
        omp_dict = sm.canonical_to_omp(e)
        e3, _ = sm.omp_entry_to_canonical("fs", omp_dict)
        self.assertTrue(sm.canonical_equal(e, e3))

    def test_b_omp_http_becomes_agy_serverUrl(self):
        e, _ = sm.omp_entry_to_canonical("r", {"url": "http://x", "type": "http"})
        agy_dict = sm.canonical_to_agy(e)
        self.assertEqual(agy_dict.get("serverUrl"), "http://x")
        self.assertNotIn("command", agy_dict)
        self.assertEqual(e.transport, "http")

    def test_c_agy_serverUrl_readable(self):
        e, _ = sm.agy_entry_to_canonical("r", {"serverUrl": "http://y"})
        self.assertEqual(e.url, "http://y")
        self.assertEqual(e.transport, "http")

    def test_d_enabled_false_equals_disabled_true(self):
        e1, _ = sm.omp_entry_to_canonical("s", {"command": "c", "enabled": False})
        e2, _ = sm.agy_entry_to_canonical("s", {"command": "c", "disabled": True})
        self.assertTrue(sm.canonical_equal(e1, e2))
        self.assertFalse(e1.enabled)
        self.assertFalse(e2.enabled)

    def test_e_agy_disabled_false_equals_omp_default(self):
        e1, _ = sm.omp_entry_to_canonical("s", {"command": "c"})
        e2, _ = sm.agy_entry_to_canonical("s", {"command": "c", "disabled": False})
        self.assertTrue(sm.canonical_equal(e1, e2))
        self.assertTrue(e1.enabled)
        self.assertTrue(e2.enabled)

    def test_f_timeout_ms_vs_seconds(self):
        e1, _ = sm.omp_entry_to_canonical("s", {"command": "c", "timeout": 60000})
        e2, _ = sm.agy_entry_to_canonical("s", {"command": "c", "timeoutSeconds": 60})
        self.assertEqual(e1.timeout_ms, 60000)
        self.assertEqual(e2.timeout_ms, 60000)
        self.assertTrue(sm.canonical_equal(e1, e2))

    def test_g_instructions_stays_omp_only(self):
        raw = {"command": "c", "instructions": False}
        e, _ = sm.omp_entry_to_canonical("s", raw)
        self.assertEqual(e.omp_extra.get("instructions"), False)
        omp_dict = sm.canonical_to_omp(e)
        self.assertEqual(omp_dict.get("instructions"), False)
        e2, _ = sm.omp_entry_to_canonical("s", omp_dict)
        self.assertTrue(sm.canonical_equal(e, e2))
        self.assertNotIn("instructions", sm.canonical_to_agy(e))

    def test_h_enabledTools_stays_agy_extra(self):
        e, _ = sm.agy_entry_to_canonical("s", {"command": "c", "enabledTools": ["a"]})
        self.assertEqual(e.agy_extra.get("enabledTools"), ["a"])
        agy_dict = sm.canonical_to_agy(e)
        self.assertEqual(agy_dict.get("enabledTools"), ["a"])
        self.assertNotIn("enabledTools", sm.canonical_to_omp(e))

    def test_i_sse_transport(self):
        e, _ = sm.omp_entry_to_canonical("s", {"type": "sse", "url": "http://s"})
        self.assertEqual(e.transport, "sse")
        self.assertEqual(e.url, "http://s")

    def test_j_command_and_url_warns_prefers_command(self):
        e, warns = sm.omp_entry_to_canonical("s", {"command": "c", "url": "http://x"})
        self.assertTrue(warns)
        self.assertEqual(e.transport, "stdio")
        self.assertEqual(e.command, "c")

    def test_k_agy_timeout_off_maps_to_none_with_warning(self):
        e, warns = sm.agy_entry_to_canonical("s", {"command": "c", "timeoutSeconds": 0})
        self.assertIsNone(e.timeout_ms)
        self.assertTrue(warns)

    def test_l_headers_env_oauth_copied_verbatim(self):
        omp_raw = {"command": "c", "env": {"K": "V"}}
        e, _ = sm.omp_entry_to_canonical("s", omp_raw)
        self.assertEqual(e.env, {"K": "V"})
        raw_http = {"url": "http://x", "headers": {"Authorization": "Bearer t"},
                    "oauth": {"client": "id"}}
        e2, _ = sm.omp_entry_to_canonical("h", raw_http)
        self.assertEqual(e2.headers, {"Authorization": "Bearer t"})
        self.assertEqual(e2.oauth, {"client": "id"})

    def test_m_omp_url_without_type_defaults_http(self):
        e, _ = sm.omp_entry_to_canonical("r", {"url": "http://x"})
        self.assertEqual(e.transport, "http")

    def test_n_canonical_equal_ignores_name(self):
        e1, _ = sm.omp_entry_to_canonical("a", {"command": "c"})
        e2, _ = sm.omp_entry_to_canonical("b", {"command": "c"})
        self.assertTrue(sm.canonical_equal(e1, e2))
        e3, _ = sm.omp_entry_to_canonical("a", {"command": "d"})
        self.assertFalse(sm.canonical_equal(e1, e3))


# ---------------------------------------------------------------------------
# Task 2: state + 3-way merge MCP
# ---------------------------------------------------------------------------

class TestState(TempHomeTest):
    def test_state_dir_under_home_no_localappdata(self):
        os.environ.pop("LOCALAPPDATA", None)
        d = sm.state_dir()
        self.assertEqual(d, sm.HOME / ".local" / "state" / "agent-sync")
        self.assertTrue(d.is_dir())
        if os.name == "posix":
            self.assertEqual(d.stat().st_mode & 0o777, 0o700)

    def test_state_dir_localappdata(self):
        d = sm.state_dir()
        self.assertEqual(d, Path(os.environ["LOCALAPPDATA"]) / "agent-sync")

    def test_project_state_path_is_sha1_json(self):
        root = self.tmp / "proj"
        root.mkdir()
        p = sm.project_state_path(root)
        self.assertEqual(p.parent, sm.state_dir())
        self.assertTrue(p.name.endswith(".json"))
        self.assertEqual(len(p.stem), 40)

    def test_load_state_missing_returns_none(self):
        self.assertIsNone(sm.load_state(self.tmp / "nope.json"))

    def test_load_state_broken_json_returns_none(self):
        p = self.tmp / "broken.json"
        p.write_text("{not json", encoding="utf-8")
        self.assertIsNone(sm.load_state(p))

    def test_save_and_load_roundtrip(self):
        p = self.tmp / "sub" / "state.json"
        sm.save_state(p, {"entries": {"s": {"transport": "stdio"}}, "skills": {}})
        self.assertEqual(sm.load_state(p), {"entries": {"s": {"transport": "stdio"}}, "skills": {}})


def _snap(entries: dict) -> dict:
    return {"entries": entries, "skills": {}}


class TestMergeMCP(TempHomeTest):
    # --- first sync (snap is None) ---
    def test_first_sync_omp_only_adds_to_agy(self):
        omp = {"mcpServers": {"s1": {"command": "c1"}}}
        r = sm.merge_mcp(omp, {}, None)
        self.assertIn("s1", r.agy_out["mcpServers"])
        self.assertEqual(r.snap["entries"]["s1"]["command"], "c1")
        self.assertTrue(r.changed)
        self.assertEqual(r.conflicts, [])

    def test_first_sync_agy_only_adds_to_omp(self):
        agy = {"mcpServers": {"s1": {"command": "c1", "disabled": False,
                                     "enabledTools": ["t"]}}}
        r = sm.merge_mcp({}, agy, None)
        self.assertIn("s1", r.omp_out["mcpServers"])
        self.assertEqual(r.snap["entries"]["s1"]["agy_extra"]["enabledTools"], ["t"])
        self.assertTrue(r.changed)

    def test_first_sync_both_equal_converges(self):
        omp = {"mcpServers": {"s1": {"command": "c1"}}}
        agy = {"mcpServers": {"s1": {"command": "c1", "disabled": False}}}
        r = sm.merge_mcp(omp, agy, None)
        self.assertEqual(r.conflicts, [])
        self.assertIn("s1", r.snap["entries"])
        # không đổi gì cả hai file
        self.assertEqual(r.omp_out, omp)
        self.assertEqual(r.agy_out, agy)
        self.assertFalse(r.changed)

    def test_first_sync_both_differ_conflict(self):
        omp = {"mcpServers": {"s1": {"command": "c1", "args": ["a"]}}}
        agy = {"mcpServers": {"s1": {"command": "c2", "disabled": False}}}
        r = sm.merge_mcp(omp, agy, None)
        self.assertEqual(len(r.conflicts), 1)
        c = r.conflicts[0]
        self.assertEqual(c["kind"], "first-sync")
        self.assertEqual(c["name"], "s1")
        self.assertIsNotNone(c["omp"])
        self.assertIsNotNone(c["agy"])
        self.assertIsNone(c["snap"])
        # không ghi gì ở server đó
        self.assertEqual(r.omp_out, omp)
        self.assertEqual(r.agy_out, agy)
        self.assertNotIn("s1", r.snap["entries"])

    def test_first_sync_both_empty(self):
        r = sm.merge_mcp({}, {}, None)
        self.assertEqual(r.snap["entries"], {})
        self.assertFalse(r.changed)
        self.assertEqual(r.conflicts, [])

    # --- merge with snapshot ---
    def test_agy_wins_when_omp_unchanged(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "old"}})
        omp = {"mcpServers": {"s1": {"command": "old"}}}
        agy = {"mcpServers": {"s1": {"command": "new", "disabled": False}}}
        r = sm.merge_mcp(omp, agy, snap)
        self.assertEqual(r.conflicts, [])
        self.assertEqual(r.omp_out["mcpServers"]["s1"]["command"], "new")
        self.assertEqual(r.snap["entries"]["s1"]["command"], "new")
        self.assertTrue(r.changed)

    def test_omp_wins_when_agy_unchanged(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "old"}})
        omp = {"mcpServers": {"s1": {"command": "new"}}}
        agy = {"mcpServers": {"s1": {"command": "old", "disabled": False}}}
        r = sm.merge_mcp(omp, agy, snap)
        self.assertEqual(r.conflicts, [])
        self.assertEqual(r.agy_out["mcpServers"]["s1"]["command"], "new")
        self.assertEqual(r.snap["entries"]["s1"]["command"], "new")
        self.assertTrue(r.changed)

    def test_both_unchanged_quiet(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "c"}})
        omp = {"mcpServers": {"s1": {"command": "c"}}}
        agy = {"mcpServers": {"s1": {"command": "c", "disabled": False}}}
        r = sm.merge_mcp(omp, agy, snap)
        self.assertFalse(r.changed)
        self.assertEqual(r.conflicts, [])

    def test_both_changed_differently_conflict(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "old"}})
        omp = {"mcpServers": {"s1": {"command": "omp-v"}}}
        agy = {"mcpServers": {"s1": {"command": "agy-v", "disabled": False}}}
        r = sm.merge_mcp(omp, agy, snap)
        self.assertEqual(len(r.conflicts), 1)
        self.assertEqual(r.conflicts[0]["kind"], "both-changed")
        self.assertEqual(r.conflicts[0]["snap"]["command"], "old")
        self.assertEqual(r.omp_out["mcpServers"]["s1"]["command"], "omp-v")
        self.assertEqual(r.agy_out["mcpServers"]["s1"]["command"], "agy-v")
        self.assertEqual(r.snap["entries"]["s1"]["command"], "old")

    def test_both_changed_same_converges(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "old"}})
        omp = {"mcpServers": {"s1": {"command": "same", "args": ["x"]}}}
        agy = {"mcpServers": {"s1": {"command": "same", "args": ["x"], "disabled": False}}}
        r = sm.merge_mcp(omp, agy, snap)
        self.assertEqual(r.conflicts, [])
        self.assertEqual(r.snap["entries"]["s1"]["command"], "same")
        self.assertEqual(r.omp_out, omp)
        self.assertEqual(r.agy_out, agy)
        self.assertFalse(r.changed)

    def test_delete_propagates(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "c"}})
        agy = {"mcpServers": {"s1": {"command": "c", "disabled": False}}}
        r = sm.merge_mcp({}, agy, snap)  # omp đã xóa
        self.assertEqual(r.conflicts, [])
        self.assertNotIn("s1", r.agy_out["mcpServers"])
        self.assertNotIn("s1", r.snap["entries"])
        self.assertTrue(r.changed)

    def test_delete_vs_modify_conflict(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "old"}})
        omp = {}  # omp đã xóa
        agy = {"mcpServers": {"s1": {"command": "modified", "disabled": False}}}
        r = sm.merge_mcp(omp, agy, snap)
        self.assertEqual(len(r.conflicts), 1)
        self.assertEqual(r.conflicts[0]["kind"], "delete-vs-modify")
        self.assertIsNone(r.conflicts[0]["omp"])
        # không đụng agy entry
        self.assertEqual(r.agy_out["mcpServers"]["s1"]["command"], "modified")

    # --- field một bên / special transports ---
    def test_sse_only_omp_entry_warns_not_written_to_agy(self):
        omp = {"mcpServers": {"legacy": {"type": "sse", "url": "http://s"}}}
        r = sm.merge_mcp(omp, {}, None)
        self.assertNotIn("legacy", r.agy_out["mcpServers"])
        self.assertIn("legacy", r.omp_out["mcpServers"])
        self.assertTrue(any("legacy" in w for w in r.warnings))
        # sse không bị coi là xóa ở agy ở lần sync sau
        r2 = sm.merge_mcp(omp, {}, r.snap)
        self.assertEqual([c for c in r2.conflicts if c["name"] == "legacy"], [])
        self.assertIn("legacy", r2.omp_out["mcpServers"])

    def test_sse_delete_from_omp_propagates_to_snapshot(self):
        omp0 = {"mcpServers": {"legacy": {"type": "sse", "url": "http://s"}}}
        r0 = sm.merge_mcp(omp0, {}, None)
        r = sm.merge_mcp({}, {}, r0.snap)  # omp xóa sse server
        self.assertNotIn("legacy", r.snap["entries"])
        self.assertEqual(r.conflicts, [])

    def test_extras_roundtrip_via_snapshot(self):
        # agy có enabledTools; omp sửa entry, agy giữ nguyên -> omp thắng,
        # enabledTools phải giữ nguyên qua snapshot
        omp0 = {"mcpServers": {"s": {"command": "c"}}}
        agy0 = {"mcpServers": {"s": {"command": "c", "disabled": False,
                                     "enabledTools": ["t1"]}}}
        r0 = sm.merge_mcp(omp0, agy0, None)
        omp1 = {"mcpServers": {"s": {"command": "c2"}}}
        agy1 = {"mcpServers": {"s": {"command": "c", "disabled": False,
                                     "enabledTools": ["t1"]}}}
        r = sm.merge_mcp(omp1, agy1, r0.snap)
        self.assertEqual(r.conflicts, [])
        self.assertEqual(r.agy_out["mcpServers"]["s"]["enabledTools"], ["t1"])
        self.assertEqual(r.agy_out["mcpServers"]["s"]["command"], "c2")

    def test_new_server_appears_on_one_side_with_snapshot(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "c"}})
        agy = {"mcpServers": {"s1": {"command": "c", "disabled": False},
                              "s2": {"command": "d", "disabled": False}}}
        r = sm.merge_mcp({}, agy, snap)
        self.assertIn("s2", r.omp_out["mcpServers"])
        self.assertEqual(r.snap["entries"]["s2"]["command"], "d")

    def test_server_removed_from_both_drops_from_snapshot(self):
        snap = _snap({"s1": {"transport": "stdio", "command": "c"}})
        r = sm.merge_mcp({}, {}, snap)
        self.assertEqual(r.snap["entries"], {})
        self.assertFalse(r.changed)


# ---------------------------------------------------------------------------
# Task 3: skills project sync
# ---------------------------------------------------------------------------

def _mk_skill(base: Path, name: str, content: str = "skill") -> None:
    d = base / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(content, encoding="utf-8")


class TestSkillsSync(TempHomeTest):
    def setUp(self):
        super().setUp()
        self.omp = self.tmp / "proj" / ".omp" / "skills"
        self.agy = self.tmp / "proj" / ".agents" / "skills"

    def test_folder_hash_stable_and_content_sensitive(self):
        _mk_skill(self.omp, "a", "v1")
        h1 = sm.folder_hash(self.omp / "a")
        h2 = sm.folder_hash(self.omp / "a")
        self.assertEqual(h1, h2)
        (self.omp / "a" / "extra.txt").write_text("x", encoding="utf-8")
        self.assertNotEqual(h1, sm.folder_hash(self.omp / "a"))

    def test_new_one_side_copies(self):
        _mk_skill(self.omp, "a")
        r = sm.sync_skills(self.omp, self.agy, {}, dry_run=False)
        self.assertEqual(r.copies, [("a", "omp->agy")])
        self.assertTrue((self.agy / "a" / "SKILL.md").exists())
        self.assertTrue(r.changed)
        self.assertIn("a", r.snapshot)

    def test_changed_one_side_propagates(self):
        _mk_skill(self.omp, "a", "v1")
        r0 = sm.sync_skills(self.omp, self.agy, {}, dry_run=False)
        _mk_skill(self.omp, "a", "v2")
        r = sm.sync_skills(self.omp, self.agy, r0.snapshot, dry_run=False)
        self.assertEqual(r.copies, [("a", "omp->agy")])
        self.assertEqual((self.agy / "a" / "SKILL.md").read_text(), "v2")

    def test_both_changed_differently_conflict(self):
        _mk_skill(self.omp, "a", "v1")
        r0 = sm.sync_skills(self.omp, self.agy, {}, dry_run=False)
        _mk_skill(self.omp, "a", "omp-v")
        _mk_skill(self.agy, "a", "agy-v")
        r = sm.sync_skills(self.omp, self.agy, r0.snapshot, dry_run=False)
        self.assertEqual(len(r.conflicts), 1)
        c = r.conflicts[0]
        self.assertEqual(c["name"], "a")
        self.assertNotEqual(c["omp_hash"], c["agy_hash"])
        self.assertEqual(c["snap_hash"], r0.snapshot["a"])
        self.assertEqual((self.omp / "a" / "SKILL.md").read_text(), "omp-v")
        self.assertEqual((self.agy / "a" / "SKILL.md").read_text(), "agy-v")

    def test_both_changed_same_converges(self):
        _mk_skill(self.omp, "a", "v1")
        r0 = sm.sync_skills(self.omp, self.agy, {}, dry_run=False)
        _mk_skill(self.omp, "a", "same")
        _mk_skill(self.agy, "a", "same")
        r = sm.sync_skills(self.omp, self.agy, r0.snapshot, dry_run=False)
        self.assertEqual(r.conflicts, [])
        self.assertEqual(r.copies, [])
        self.assertEqual(r.snapshot["a"], sm.folder_hash(self.omp / "a"))

    def test_delete_propagates(self):
        _mk_skill(self.omp, "a")
        r0 = sm.sync_skills(self.omp, self.agy, {}, dry_run=False)
        import shutil as _sh
        _sh.rmtree(self.omp / "a")  # omp xóa
        r = sm.sync_skills(self.omp, self.agy, r0.snapshot, dry_run=False)
        self.assertEqual(r.conflicts, [])
        self.assertFalse((self.agy / "a").exists())
        self.assertNotIn("a", r.snapshot)
        self.assertTrue(r.changed)

    def test_delete_vs_modify_conflict(self):
        _mk_skill(self.omp, "a", "v1")
        r0 = sm.sync_skills(self.omp, self.agy, {}, dry_run=False)
        import shutil as _sh
        _sh.rmtree(self.omp / "a")
        _mk_skill(self.agy, "a", "modified")
        r = sm.sync_skills(self.omp, self.agy, r0.snapshot, dry_run=False)
        self.assertEqual(len(r.conflicts), 1)
        self.assertEqual(r.conflicts[0]["name"], "a")
        self.assertTrue((self.agy / "a" / "SKILL.md").read_text() == "modified")

    def test_nested_invalid_warns(self):
        # folder con thiếu SKILL.md -> warning, bỏ qua
        (self.omp / "weird").mkdir(parents=True)
        (self.omp / "weird" / "README.md").write_text("x", encoding="utf-8")
        _mk_skill(self.omp, "good")
        r = sm.sync_skills(self.omp, self.agy, {}, dry_run=False)
        self.assertTrue(any("weird" in w for w in r.warnings))
        self.assertNotIn("weird", r.snapshot)
        self.assertIn("good", r.snapshot)

    def test_dry_run_writes_nothing(self):
        _mk_skill(self.omp, "a")
        r = sm.sync_skills(self.omp, self.agy, {}, dry_run=True)
        self.assertEqual(r.copies, [("a", "omp->agy")])
        self.assertFalse((self.agy / "a").exists())
        # snapshot vẫn tính hash sau copy tưởng tượng
        self.assertEqual(r.snapshot["a"], sm.folder_hash(self.omp / "a"))

    def test_missing_dir_treated_as_empty(self):
        _mk_skill(self.agy, "a")
        omp_missing = self.tmp / "proj" / ".omp" / "skills"  # chưa tồn tại
        r = sm.sync_skills(omp_missing, self.agy, {}, dry_run=False)
        self.assertEqual(r.copies, [("a", "agy->omp")])
        self.assertTrue((omp_missing / "a" / "SKILL.md").exists())

    def test_first_sync_both_present_different_hashes_conflict(self):
        _mk_skill(self.omp, "a", "omp-v")
        _mk_skill(self.agy, "a", "agy-v")
        r = sm.sync_skills(self.omp, self.agy, {}, dry_run=False)
        self.assertEqual(len(r.conflicts), 1)
        self.assertEqual(r.copies, [])


# ---------------------------------------------------------------------------
# Task 4: CLI — sync / setup / doctor / --dry-run / auto-discovery
# ---------------------------------------------------------------------------

class TestFindProjectRoot(TempHomeTest):
    def test_finds_marker_three_levels_up(self):
        root = self.tmp / "proj"
        (root / ".git").mkdir(parents=True)
        deep = root / "a" / "b"
        deep.mkdir(parents=True)
        self.assertEqual(sm.find_project_root(deep), root)

    def test_none_when_no_marker(self):
        (self.tmp / "empty").mkdir()
        self.assertIsNone(sm.find_project_root(self.tmp / "empty"))

    def test_all_marker_kinds(self):
        for marker in (".omp/mcp.json", ".agents/mcp_config.json",
                       ".omp/skills", ".agents/skills"):
            root = self.tmp / marker.replace("/", "_")
            (root / marker).parent.mkdir(parents=True)
            (root / marker).touch()
            self.assertEqual(sm.find_project_root(root / "sub"), root,
                             f"marker {marker}")


class TestRunSync(TempHomeTest):
    def _global_cfgs(self):
        omp = sm.HOME / ".omp" / "agent" / "mcp.json"
        agy = sm.HOME / ".gemini" / "config" / "mcp_config.json"
        return omp, agy

    def test_dry_run_first_sync_writes_nothing(self):
        omp, agy = self._global_cfgs()
        omp.parent.mkdir(parents=True)
        omp.write_text(json.dumps({"mcpServers": {"s1": {"command": "c1"}}}), encoding="utf-8")
        rc = sm.run_sync(global_=True, project=None, dry_run=True)
        self.assertEqual(rc, 0)
        self.assertFalse(agy.exists())
        self.assertFalse((sm.state_dir() / "global.json").exists())

    def test_real_sync_writes_and_state(self):
        omp, agy = self._global_cfgs()
        omp.parent.mkdir(parents=True)
        omp.write_text(json.dumps({"mcpServers": {"s1": {"command": "c1"}}}), encoding="utf-8")
        rc = sm.run_sync(global_=True, project=None, dry_run=False)
        self.assertEqual(rc, 0)
        data = json.loads(agy.read_text(encoding="utf-8"))
        self.assertIn("s1", data["mcpServers"])
        state = json.loads((sm.state_dir() / "global.json").read_text(encoding="utf-8"))
        self.assertEqual(state["entries"]["s1"]["command"], "c1")
        # sync lần nữa -> idempotent
        rc2 = sm.run_sync(global_=True, project=None, dry_run=True)
        self.assertEqual(rc2, 0)

    def test_conflict_exit_1_no_write(self):
        omp, agy = self._global_cfgs()
        omp.parent.mkdir(parents=True)
        omp.write_text(json.dumps({"mcpServers": {"s1": {"command": "omp-v"}}}), encoding="utf-8")
        agy.parent.mkdir(parents=True)
        agy.write_text(json.dumps({"mcpServers": {"s1": {"command": "agy-v", "disabled": False}}}), encoding="utf-8")
        for dry in (True, False):
            rc = sm.run_sync(global_=True, project=None, dry_run=dry)
            self.assertEqual(rc, 1)
        # dry-run không ghi gì; sync thật giữ nguyên hai phía
        self.assertEqual(json.loads(omp.read_text())["mcpServers"]["s1"]["command"], "omp-v")
        self.assertEqual(json.loads(agy.read_text())["mcpServers"]["s1"]["command"], "agy-v")

    def test_broken_json_exit_2(self):
        omp, _ = self._global_cfgs()
        omp.parent.mkdir(parents=True)
        omp.write_text("{broken", encoding="utf-8")
        self.assertEqual(sm.run_sync(global_=True, project=None, dry_run=True), 2)

    def test_project_scope_mcp_and_skills(self):
        root = self.tmp / "proj"
        (root / ".omp").mkdir(parents=True)
        (root / ".omp" / "mcp.json").write_text(
            json.dumps({"mcpServers": {"p1": {"command": "pc"}}}), encoding="utf-8")
        _mk_skill(root / ".agents" / "skills", "sk1")
        rc = sm.run_sync(global_=False, project=root, dry_run=False)
        self.assertEqual(rc, 0)
        proj_agy = root / ".agents" / "mcp_config.json"
        self.assertIn("p1", json.loads(proj_agy.read_text())["mcpServers"])
        self.assertTrue((root / ".omp" / "skills" / "sk1" / "SKILL.md").exists())
        state = json.loads(sm.project_state_path(root).read_text())
        self.assertIn("p1", state["entries"])
        self.assertIn("sk1", state["skills"])

    def test_project_skills_conflict_exit_1(self):
        root = self.tmp / "proj"
        _mk_skill(root / ".omp" / "skills", "sk", "omp-v")
        _mk_skill(root / ".agents" / "skills", "sk", "agy-v")
        rc = sm.run_sync(global_=False, project=root, dry_run=True)
        self.assertEqual(rc, 1)
        self.assertEqual((root / ".omp" / "skills" / "sk" / "SKILL.md").read_text(), "omp-v")


class TestRunSetup(TempHomeTest):
    def test_writes_manifest_idempotent(self):
        rc = sm.run_setup()
        self.assertEqual(rc, 0)
        manifest = sm.HOME / ".gemini" / "config" / "skills.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        expected = str(Path(sm.__file__).resolve().parents[2])
        self.assertIn({"path": expected}, data["entries"])
        # idempotent
        rc2 = sm.run_setup()
        self.assertEqual(rc2, 0)
        self.assertEqual(json.loads(manifest.read_text())["entries"],
                         [{"path": expected}])


class TestMainDispatch(TempHomeTest):
    def test_main_sync_project_dry_run(self):
        root = self.tmp / "proj"
        (root / ".git").mkdir(parents=True)
        (root / ".omp").mkdir()
        (root / ".omp" / "mcp.json").write_text(
            json.dumps({"mcpServers": {"p1": {"command": "pc"}}}), encoding="utf-8")
        rc = sm.main(["sync", "--project", str(root), "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertFalse((root / ".agents" / "mcp_config.json").exists())

    def test_main_doctor(self):
        self.assertEqual(sm.main(["doctor"]), 0)

    def test_main_setup(self):
        self.assertEqual(sm.main(["setup"]), 0)


class TestDoctor(TempHomeTest):
    def test_doctor_reports_and_exit_0(self):
        rc = sm.run_doctor()
        self.assertEqual(rc, 0)

    def test_doctor_broken_json_exit_2(self):
        (sm.HOME / ".omp" / "agent").mkdir(parents=True)
        (sm.HOME / ".omp" / "agent" / "mcp.json").write_text("{broken", encoding="utf-8")
        self.assertEqual(sm.run_doctor(), 2)

# ---------------------------------------------------------------------------
# secretscan: quét secret trong staged diff / file trước khi commit
# LƯU Ý: token dưới đây là FAKE (fixture trong test file này thôi). Test file
# nằm trong dotfiles nên nếu chính nó được stage, nó có thể khớp pattern —
# trade-off đã chấp nhận trong spec; đây không phải secret thật.
# ---------------------------------------------------------------------------

# SECRETSCAN-FIXTURE: 2 dòng dưới cố tình giống key để bắt regex — giả.
FAKE_GHP = "ghp_" + "A" * 32      # SECRETSCAN-FIXTURE github_token
FAKE_JWT = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV"  # SECRETSCAN-FIXTURE

# Placeholder an toàn: KHÔNG được khớp pattern nào. Tên biến phải ngoài
# keyword list (api_key/secret/token/...) vì class giá trị của pattern
# gán key=value CHỨA '_' — secret thật có underscore phải bị bắt.
SAFE_PLACEHOLDER = 'fixture_value = "TOKEN_PLACEHOLDER_VALUE"'


class TestScanSecrets(unittest.TestCase):
    """Test trực tiếp hàm lõi scan_secrets()."""

    def test_detects_each_pattern(self):
        samples = [
            ("jwt", FAKE_JWT),
            ("github_token", FAKE_GHP),
            ("github_pat_token", "github_pat_" + "a" * 22),
            ("anthropic_key", "sk-ant-api03-xyz"),  # SECRETSCAN-FIXTURE
            ("openai_key", "sk-" + "b" * 24),
            ("slack_token", "xoxb-123-456-abcdef"),  # SECRETSCAN-FIXTURE
            ("aws_key", "AKIAIOSFODNN7EXAMPLE"),  # SECRETSCAN-FIXTURE
            ("google_api_key", "AIza" + "a" * 35),
            ("pem_private_key", "-----BEGIN RSA PRIVATE KEY-----"),  # SECRETSCAN-FIXTURE
            ("bearer", "Authorization: Bearer " + "c" * 24),
            ("secret_assignment", 'secret = "abcdefghijklmnop"'),  # SECRETSCAN-FIXTURE
            ("secret_assignment", 'api_key = "ab_cd-ef_gh-ij_kl"'),  # SECRETSCAN-FIXTURE
        ]
        for name, text in samples:
            hits = sm.scan_secrets(text)
            self.assertTrue(hits, f"phải bắt {name}: {text[:24]}...")
            self.assertTrue(any(h.pattern == name for h in hits),
                            f"{name}: hit sai tên: {[h.pattern for h in hits]}")

    def test_placeholder_no_match(self):
        clean_lines = [
            SAFE_PLACEHOLDER,
            "token = CHANGE_ME",
            "ghp_short",
            "commit 0123456789abcdef0123456789abcdef01234567",
            "Authorization: Bearer ${TOKEN}",
        ]
        for line in clean_lines:
            self.assertEqual(sm.scan_secrets(line), [],
                             f"không được match: {line!r}")

    def test_hit_fields_and_excerpt_cap(self):
        text = "line1 ok\n" + 'token = "' + FAKE_GHP + '"\nline3 ok\n'
        hits = sm.scan_secrets(text)
        self.assertTrue(hits)
        self.assertEqual(hits[0].line_no, 2)
        self.assertLessEqual(len(hits[0].excerpt), 80)

    def test_empty_and_multiline(self):
        self.assertEqual(sm.scan_secrets(""), [])
        hits = sm.scan_secrets("ok\n\nsecret = abcdefghijklmnop\nok\n")
        self.assertEqual([h.line_no for h in hits], [3])

    def test_fixture_marker_skips_line(self):
        text = ('api_key = "ab_cd-ef_gh-ij_kl_mn"  # SECRETSCAN-FIXTURE\n'
                'api_key = "ab_cd-ef_gh-ij_kl_mn"\n')  # SECRETSCAN-FIXTURE (string literal ở dòng trên)
        hits = sm.scan_secrets(text)
        self.assertEqual([h.line_no for h in hits], [2])


class TestSecretscanCLI(TempHomeTest):
    """Test exit codes qua run_secretscan()/main(): --file và --staged."""

    def _git(self, repo: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(repo), *args], check=True,
                       capture_output=True, text=True)

    def _init_repo(self, repo: Path) -> None:
        repo.mkdir(parents=True)
        self._git(repo, "init", "-q")
        self._git(repo, "config", "user.email", "t@t")
        self._git(repo, "config", "user.name", "t")

    def test_file_clean_exit_0(self):
        f = self.tmp / "clean.txt"
        f.write_text(SAFE_PLACEHOLDER + "\n", encoding="utf-8")
        self.assertEqual(sm.main(["secretscan", "--file", str(f)]), 0)

    def test_file_dirty_exit_1(self):
        f = self.tmp / "dirty.txt"
        f.write_text("ok\n" + 'token = "' + FAKE_GHP + '"\n', encoding="utf-8")
        self.assertEqual(sm.main(["secretscan", "--file", str(f)]), 1)

    def test_file_missing_exit_2(self):
        self.assertEqual(
            sm.main(["secretscan", "--file", str(self.tmp / "nope.txt")]), 2)

    def test_staged_clean_exit_0(self):
        repo = self.tmp / "repo"
        self._init_repo(repo)
        (repo / "a.txt").write_text("hello world\n", encoding="utf-8")
        self._git(repo, "add", "a.txt")
        self.assertEqual(sm.run_secretscan(staged=True, root=repo), 0)

    def test_staged_dirty_exit_1(self):
        repo = self.tmp / "repo"
        self._init_repo(repo)
        (repo / "a.txt").write_text("hello\n", encoding="utf-8")
        self._git(repo, "add", "a.txt")
        (repo / "a.txt").write_text(
            "hello\n" + 'k = "' + FAKE_GHP + '"\n', encoding="utf-8")
        self._git(repo, "add", "a.txt")
        self.assertEqual(sm.run_secretscan(staged=True, root=repo), 1)

    def test_staged_no_git_exit_2(self):
        self.assertEqual(sm.run_secretscan(staged=True, root=self.tmp), 2)

    def test_staged_root_override_via_main(self):
        repo = self.tmp / "repo"
        self._init_repo(repo)
        (repo / "a.txt").write_text('k = "' + FAKE_GHP + '"\n', encoding="utf-8")
        self._git(repo, "add", "a.txt")
        self.assertEqual(
            sm.main(["secretscan", "--staged", "--root", str(repo)]), 1)

    def test_staged_removed_lines_ignored(self):
        """Secret trên dòng bị XÓA (-) không tính là match mới."""
        repo = self.tmp / "repo"
        self._init_repo(repo)
        (repo / "a.txt").write_text('old = "' + FAKE_GHP + '"\n', encoding="utf-8")
        self._git(repo, "add", "a.txt")
        self._git(repo, "commit", "-qm", "init")
        (repo / "a.txt").write_text("new safe content\n", encoding="utf-8")
        self._git(repo, "add", "a.txt")
        self.assertEqual(sm.run_secretscan(staged=True, root=repo), 0)
