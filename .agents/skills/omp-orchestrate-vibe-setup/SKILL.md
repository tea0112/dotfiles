---
name: omp-orchestrate-vibe-setup
description: "Bật vibe mode / orchestrate trong omp: vibe lưu theo session (resume giữ lại), keyword orchestrate per-message, AGENTS.md delegation (đã cài + verify hành vi thật) — template /orch đã bị user loại bỏ"
x-omp-provenance:
  generator: manage_skill
  created: 2026-12-19T01:59:34.353Z
  updated: 2026-12-19T02:08:38.634Z
  sessions:
    - 01a28c05-b023-7651-a60d-baf396587581
  projects:
    - /tmp
---

# Vibe mode / orchestrate trong omp

Không có config hay CLI flag nào tự bật vibe mode / orchestrate khi start session.

**Quyết định của user (19/12/2026): KHÔNG dùng prompt template `/orch`** — đã tạo rồi lại xóa `~/.omp/agent/prompts/orch.md`. User thà dùng vibe mode. Đừng đề xuất lại template kiểu này.

## AGENTS.md delegation (ĐÃ CÀI, 19/12/2026)
`~/.omp/agent/AGENTS.md` có mục `## Delegation`: việc nhiều file/chia được → dispatch parallel task subagents, verify từng phase; 1 file < ~30 dòng → inline.

**Đã verify HÀNH VI THẬT** (không chỉ là prompt chết): headless test `omp -p` với task 3 module Python rời nhau → transcript session ghi 5 lần gọi `task` + 3 lần `wait` (3 subagents song song viết 1 file mỗi con), orchestrator verify xong mới báo done; 21s tổng. Cách test hành vi: task chia được nhiều file, chạy `omp -p`, grep `"name":"task"` trong file `.jsonl` của session (`--session-dir` để kiểm soát vị trí).

Lưu ý cơ chế: AGENTS.md nạp 1 lần vào system prompt lúc start session (không bơm per-message), sống qua mọi compaction (compact chỉ đập vào lịch sử hội thoại, không đụng system prompt), subagents KHÔNG kế thừa. Sửa file chỉ hiệu lực ở session mới.

## Vibe mode (cách user chọn khi muốn director/workers)
- Bật: `/vibe <mô tả việc>` hoặc `/vibe` rồi mô tả ở message sau. `/vibe` lần nữa để tắt (kill mọi worker).
- KHÔNG có flag start-fresh-in-vibe. Mode được lưu theo session → `omp -c` hoặc `omp -r <id>` resume là vibe tự bật lại, workers xong turn idle chờ lệnh.
- Không ghép được với plan mode / goal mode (kể cả khi paused).
- Worker: `fast` = smol role, `good` = task role (đổi trong `/model` hoặc `/agents`).
- Mỗi worker là session model riêng — đốt token song song. Worker chạy mà director read-only: verify phải giao cho worker.

## Orchestrate (magic keyword, per-message)
- Gõ `orchestrate` đứng riêng trong prompt → omp bơm hướng dẫn chia subagents song song + verify từng phase cho đúng message đó.
- Shell alias `alias ovo='omp orchestrate'` để message đầu luôn chứa keyword.

## Always-on không cần gõ (yếu hơn, model tự đọc)
`~/.omp/agent/AGENTS.md` thêm mục Delegation: việc nhiều file/lớn → dispatch task subagents song song, verify từng phase; việc nhỏ 1 file → inline.

## Keyword matching (strict)
- Đúng chữ thường, đứng riêng: `orchestrate,` tính; `orchestrate.ts`, `orchestrated` không tính.
- Trong inline code / fenced block / HTML tag bị ignore.
- `orchestrate` cần subagents tool, `jevify` cần eval, `workflowz` cần cả hai — tool tắt thì keyword vô hiệu.

## Bật/tắt keyword
```sh
omp config set magicKeywords.enabled false   # tất cả
omp config set magicKeywords.orchestrate false  # một cái (workflowz key là magicKeywords.workflow, không có z)
```
