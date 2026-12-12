---
name: agent-sync
description: Sync MCP config và skills hai chiều giữa omp và Antigravity CLI (agy) ở cả global lẫn project scope, có merge 3-way và báo conflict. Use when the user wants to đồng bộ MCP servers hoặc skills giữa omp và agy, sync project MCP config, or report MCP/skill conflict giữa hai agent — but NOT for cross-machine sync (dùng skill omp-mcp-cross-machine-sync) or for changing LLM providers/models.
---

# agent-sync

Đồng bộ hai chiều giữa **omp** (`.omp/mcp.json`, `.omp/skills/`) và **Antigravity CLI** (`mcp_config.json`, skills manifest), global lẫn project scope.

Script: `scripts/sync_mcp.py` — Python 3.10+ stdlib only, chạy được Linux và Windows/PowerShell.

## Khi nào chạy

- User bảo "sync MCP / sync skills / đồng bộ config giữa omp và agy".
- Sau khi thêm/xóa/sửa MCP server ở một bên và muốn bên kia cập nhật theo.
- User hỏi hiện trạng config MCP/skills → `doctor`.
- agy chưa thấy skills global → `setup` (ghi manifest `~/.gemini/config/skills.json`).

Đừng dùng cho: cross-machine sync (skill `omp-mcp-cross-machine-sync`), đổi provider/model, sync AGENTS.md/rules/hooks.

## Quy trình (BẮT BUỘC)

1. **Luôn chạy `--dry-run` TRƯỚC khi ghi thật:**

   ```sh
   # Linux
   python3 <skill_folder>/scripts/sync_mcp.py sync --dry-run
   # Windows (PowerShell)
   python <skill_folder>\scripts\sync_mcp.py sync --dry-run
   ```

2. Đọc output:
   - Không conflict → chạy lại **không có** `--dry-run` để ghi thật.
   - Có `CONFLICT` → **exit 1**, script in 3 trạng thái (omp / agy / snapshot) từng entry. TRÌNH BÀY cho user cả 3 trạng thái và HỎI user giữ phía nào — KHÔNG tự chọn phía, KHÔNG sửa file để "giải" conflict hộ. User sửa 1 trong 2 file rồi chạy lại sync.
   - Conflict xóa-vs-sửa: hỏi rõ user muốn xóa hay giữ bản sửa.
3. Sau sync thật, chạy lại `--dry-run` — phải báo không còn gì để ghi ("đã khớp"). Nếu vẫn đề xuất thay đổi → lỗi runtime, xem mục *Tự tiến hóa*.
4. `doctor` khi user hỏi hiện trạng: liệt kê server mỗi bên, cảnh báo sse / thiếu state / project file chưa gitignore.
5. `setup` khi agy skills.json manifest thiếu hoặc user mới setup máy: nối skills home (dotfiles) vào agy manifest; omp side tự skip nếu đã symlink.

## Flags

- `sync` (mặc định): global + project tự phát hiện từ cwd (marker: `.git`, `.omp/mcp.json`, `.agents/mcp_config.json`, `.omp/skills`, `.agents/skills`).
- `--global`: chỉ global. `--project [PATH]`: chỉ project. `--all`: global + project.
- `--dry-run`: không ghi gì; conflict → exit 1.
- `snapshot`: tạo/làm mới snapshot từ trạng thái hiện tại — CHỈ khi user chủ động bỏ qua conflict (ghi đè baseline).

## Lưu ý vận hành

- ~60 skills từ dotfiles sẽ hiện trong agy qua manifest, mỗi description ăn vào budget 20k-token customization của agy. Nếu agy bị đắt token: thêm `exclude` vào `~/.gemini/config/skills.json`.
- State (snapshot merge) nằm ngoài repo: `~/.local/state/agent-sync/` (Windows: `%LOCALAPPDATA%\agent-sync`), mode 0700. Không commit vào dotfiles.
- `.agents/mcp_config.json` ở project là file máy-cục bộ — `doctor` sẽ nhắc nếu chưa được `.gitignore` phủ.
- Secrets (`headers`, `env`, `oauth`) copy nguyên văn giữa hai file; snapshot giữ nguyên văn trong state dir.
- Server `type: sse` của omp không hỗ trợ trên agy — chỉ giữ ở omp, cảnh báo một lần mỗi tên.

## Tự tiến hóa

Khi gặp lỗi runtime, KHÔNG chỉ report — sửa ngay nếu lỗi nằm trong tầm tự sửa:

- **Trong tầm tự sửa:** script crash, exit code != 0 ngoài conflict đã định nghĩa, JSON schema lạ, field mới của omp/agy không nhận diện, runtime đổi hành vi (ví dụ agy CLI mới đổi tên field).
- **Vòng sửa:**
  1. Chẩn đoán nguyên nhân gốc (không vá triệu chứng).
  2. Vá `scripts/sync_mcp.py` — giữ stdlib-only và mọi constraint trong spec (không symlink, không hardcode path, portable Linux/Windows).
  3. Thêm/điều chỉnh test trong `scripts/test_sync_mcp.py` để bắt được lỗi đó (test phải fail trước khi vá, pass sau khi vá).
  4. `python3 -m unittest` trong `scripts/` — toàn PASS.
  5. Chạy lại đúng thao tác vừa fail để xác nhận đã hết.
- Test cũ sai theo hành vi runtime mới (schema đổi) được phép cập nhật, nhưng phải ghi rõ vào *Lịch sử sửa lỗi* bên dưới.
- **Không sửa được** (không reproduce được, hoặc phải đổi design) → DỪNG, report user, KHÔNG vá bừa.

### Tự commit + push an toàn (bắt buộc sau khi vá PASS)

Khi vá lỗi thành công (toàn bộ test PASS) và đã ghi vào *Lịch sử sửa lỗi*, TỰ commit + push dotfiles theo đúng thứ tự sau — KHÔNG bao giờ bỏ qua bước quét secret:

1. **Stage CHỈ folder skill này** — không đụng file dirty khác của user, không dùng `git add -A`:

   ```sh
   git -C ~/dotfiles add .agents/skills/agent-sync
   ```

2. **Quét secret trước khi commit:**

   ```sh
   # Linux
   python3 <skill_folder>/scripts/sync_mcp.py secretscan --staged
   # Windows (PowerShell)
   python <skill_folder>\scripts\sync_mcp.py secretscan --staged
   ```

   - **Exit 1** (có match) → KHÔNG commit KHÔNG push. Gỡ staged:
     `git -C ~/dotfiles restore --staged .agents/skills/agent-sync`,
     report cho user từng match (tên pattern + dòng) và DỪNG.
   - **Exit 2** (git lỗi) → report user, DỪNG.
   - **Exit 0** (sạch) → bước 3.
3. **Commit** với subject `fix(agent-sync): <triệu chứng ngắn> (<yyyy-mm-dd>)` — không `-A`, không commit file khác.
4. **Push**: `git -C ~/dotfiles push`. Push fail (mạng/remote) → report user, commit giữ ở local, KHÔNG retry vô hạn.
5. **Test fixtures chứa token giả phải dùng placeholder KHÔNG khớp pattern** (vd `fixture_value = "TOKEN_PLACEHOLDER_VALUE"` — tên biến ngoài keyword list `api_key/secret/token/...`; giá trị chứa `_` vẫn bị quét bình thường, đừng đá `_` khỏi pattern chỉ để fixture qua). Nếu fixture cố tình khớp pattern để test scanner, phải ghi chú "fake" ngay cạnh và chấp nhận rằng test file khi được commit cũng bị quét.

## Lịch sử sửa lỗi

- 2026-12-12 — tạo skill; chưa có lỗi runtime nào được ghi nhận.
