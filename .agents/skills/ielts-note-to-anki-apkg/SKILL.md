---
name: ielts-note-to-anki-apkg
description: "Building a principles-compliant Anki .apkg deck (images bundled, Cloze + Basic, one answer per card, chain-cloze for enumerations, per-sentence production cards) from an IELTS study note in the vault, via genanki script in ~/Downloads/cam16-t1-anki-build; conventions verified 2027-01-02 over 3 full per-card Mindlet audit rounds plus user GUI feedback (15 defects + 1 restructure fixed); card standard is the ACTION, never length — production backs are ONE sentence, Tái sử dụng lines are fill-in formulas"
x-omp-provenance:
  generator: manage_skill
  created: 2027-01-02T02:19:45.727Z
  updated: 2027-01-02T03:20:48.374Z
  sessions:
    - 01a2d40a-09a1-7636-a507-46d5452b78e9
    - 01a2d44f-616a-7634-a058-0f3e7f6a0144
  projects:
    - /home/theo/Downloads
---

Build a Vietnamese-guided IELTS study note into an Anki deck. Reference implementation: `~/Downloads/cam16-t1-anki-build/build_deck.py` (genanki 0.13.1 in `.venv`, output `~/Downloads/cam16-t1-task1.apkg`, 79 cards over 9 groups for Cambridge 16 Test 1 Task 1; 3-round full per-card Mindlet audit 2027-01-02 (15 defects fixed) plus a GUI-feedback round where the user rejected whole-paragraph production backs).

## Compliance rules (hard — user audits every deck against their Mindlet rules note)
User's rules note: `~/Documents/Theo/Self-improvement/Quy tắc làm flashcard — phương pháp Mindlet (2027-01-02).md`. Violations found in review rounds — do NOT repeat:
- **The standard for judging a card is the ACTION it trains, never its length**: a short back with labeled context does not legitimize a card whose recallable answer is exam-visible boilerplate. The one-breath test and "Bối cảnh:" labeling are necessary conditions, not sufficient ones.
- **One answer per card**: front asks exactly one question; back's recallable answer is ONE item. Extra facts allowed on the back only as labeled context ("Bối cảnh: ..."). A second recalled answer with its own label ("Đáp án cho...") is a defect — relabel as Bối cảnh.
- **One idea per blank**: a cloze deletion must not fuse two atoms (e.g. a comparison frame + a specific number — the number already has its own data card).
- **No list answers**: a back enumerating ≥3 items is a defect → `chain()` cloze (full numbered list visible, exactly ONE item deleted per note, one note per missing item) or split per item. Never a Basic card with a list answer.
- **No leading yes/no (coin-flip) fronts**: "Có được X không?" where X is obviously disallowed telegraphs "Không" (also: "(thay vì tự sáng tạo)" framing telegraphs "Đúng"). Ask the real knowledge open ("Vì sao...?", "Nên chọn loại mốc nào...?") or ask a quantity ("dùng mấy từ nối...?").
- **Pin scope in yes/no fronts** if a yes/no survives: "khi đưa vào bài" is ambiguous (whole essay vs one sentence) → two expected answers. Name the scope literally ("Trong MỘT câu ghép...").
- **Don't memorize exam-visible boilerplate verbatim** (Mindlet #20): text printed on the exam paper (the Task 1 instruction sentence) must not be the primary answer — test the ACTION it requires; keep the verbatim string only as trailing "Bối cảnh" reference.
- **Two cards must not converge on the same recallable string** (round 3): a precision/wording-choice card whose answer collapses into the same phrase as the neighbouring data card is near-duplicate interference. Keep the second atom only if its answer is genuinely different — the REASON, not the value: front "Vì sao mốc 2019 không chốt cứng 10 giờ?" instead of "chốt exactly 10 hay just over 10?". An A/B front with a tell ("để nhắm band 8") is also R8 tung xu.
- **No IPA (or any pronunciation) of the answer on the front** (caught by user): a VI→EN vocab hint may give the VN meaning, never the answer's IPA — IPA belongs on the back "Nghĩa:" line only.
- **No duplicate cards** (G5 Overview ≈ G8 Overview, G8 ≈ G7 nominalization were caught).
- Cloze cards: exactly one `{{c1::}}` per note; hint line in `.q` div is NOT clozed.
- Data cards: one milestone per card, never two numbers in one front.
- **No out-of-deck references**: fronts or backs must not cite vault sections ("Phụ lục 1" slipped into 7 cards before being caught); inline the content (e.g. "mọi đợt tăng mạnh trên biểu đồ đường" instead of "khung Phụ lục 1").
- **No cross-card references** on fronts ("như đã học") — embed the actual prompt text + chart images.
- **No practice/rehearsal cards**: a timed "write the full essay in 20 min" card is a workflow activity, not a flashcard (no recallable answer, fails the one-breath test). Timed full-essay practice lives outside the deck.
- **Production backs are ONE sentence** (user rejected paragraph backs as "to đùng"): split every multi-sentence section into per-sentence production cards — every sentence of the model essay gets exactly one card (front = chart/prompt + a content cue naming what to write; back = that one sentence). One breath, one answer.
- **"Tái sử dụng:" lines are fill-in formulas, not trend descriptions**: "xu hướng tăng đều, không vọt lố" teaches nothing actionable — write "[đối tượng] + rose steadily to + [mức] + in + [năm]" so the learner can slot any subject/number into the frame.
- **Application/transform cards that compose several transforms get a "Cấu trúc:" mapping line** on the back ("was accompanied by = đi kèm — thay whereas; a significant increase ← increased significantly; …") — a rewrite that silently introduces a new frame (was accompanied by) is unlearnable without showing where each piece came from.
- **Strategy/why cards that discuss a chart get that chart's image on the back** ("Biểu đồ:" label) — a crossing-point or grouping card without its picture forces the learner to reason blind.

## Deck structure (9 groups, insertion order = study order)
1. Luật chơi (`rules`) — exam mechanics as separate cards (weights/word-counts/action-of-the-instruction/tone).
2. Nền tảng & lỗi (`foundation`) — user's own past mistakes; contrast pairs (while/whereas) split into 2 cards + 1 scope card.
3. Paraphrase (`paraphrase`, Cloze) — prompt-fragment → paraphrase, one cloze per piece, full intro sentence visible; each card gets its own "Vì sao:" line appended to the shared PARA_EXTRA.
4. Khung từ vựng (`vocab`, Cloze) — reusable frames in verbatim essay sentences; hint gives the VN meaning only (never the answer's IPA); overlapping cloze on the same sentence with different angles is valid (Woźniak #10).
5. Chiến lược (`strategy`) — 4 parts as separate task cards; grouping cards; crossing-point why.
6. Đọc số liệu (`data`) — front = chart `<img>` + single milestone; back = number + verbatim sentence + use().
   - Trend-shape vocab cards (surge/rise/drop/dip/remain unchanged/dip-noun/dramatic rise) get the relevant chart on the BACK under a "Biểu đồ:" label (Woźniak #6) — never on the front; connector/frame cards get no image.
7. Nâng cấp Band 8 (`band-8`) — 1 rule card + one card per transform pair + application cards (rewrite full sentences; front length justified by the source sentence).
8. Công thức viết (`recipe`) — chain() cloze over sentence-assembly pieces.
9. Thử thách (`challenge`) — per-SENTENCE production cards only: 1 intro + 2 overview + 4 body-1 + 2 body-2 (one per model-essay sentence; front = prompt/chart + content cue, back = that one sentence). No section-paragraph backs, no mock card.

## Build details
- genanki: Cloze model needs `model_type=1` (CLOZE); Basic model with `{{Front}}<hr id=answer>{{Back}}`; shared CSS uses `color: inherit` + `.nightMode` override only (light/dark safe).
- Images: script must be self-contained — `_sync_image(vault_name, dest)` copies from the vault `_images/` dir into the build dir when missing/hash-differs, before `pkg.media_files`. Reference as `<img class="chart" src="renamed.png">`.
- Backs self-contained: meaning (VN) + verbatim EN sentence + reuse note. NEVER file/line/vault-section references or "xem thẻ khác".
- guids are index-based (`genanki.guid_for(deck, tag, index)`) — after any content change, tell user to **delete the deck in Anki and import fresh** (import-over leaves stale cards).
- Script has a built-in verify block: unzips the apkg, sqlite-counts notes/cards, checks 1 cloze per note, no ≥2-'?' fronts, no ≥3-item Basic list backs, no full-essay note, chart sha256 vs vault; prints ALL CHECKS PASSED. Keep the verify section lean — dead no-op blocks accumulate when cards are removed.

## Audit protocol (proven 2027-01-02, 3 rounds)
Fan out one reviewer agent per group bundle (rules+foundation / paraphrase+vocab / strategy+data / band-8+recipe+challenge) with: the Mindlet rules note, build_deck.py, the source note, and the numbered hard-rule list above; require per-card PASS/DEFECT with quoted rule + concrete fix. Round 1 catches structural defects; round 2 catches subtler ones (out-of-deck references, coin-flip fronts, two-idea blanks); round 3 catches convergence/interference between neighbouring cards. Verdicts can flip between rounds (a precision card passed in round 2 was a defect in round 3) — the later, stricter verdict wins once the action-over-length standard is in play. Then apply fixes, rebuild, re-verify. Never delete or restructure cards on a vague complaint (e.g. "thẻ quá lớn") — present options and let the user decide.

## Review advice to give user (from the Mindlet article)
Answer before flipping; grade honestly (fuzzy=Hard); don't drop known cards (Karpicke & Roediger 2008: 80% vs 33-36%); enable FSRS (desired retention 0.90); don't study groups in the same order forever.
