---
name: gemini-learning-mode
description: Use ONLY when the task requires actually driving Gemini web's Learning mode ("Học tập" chip / menu item "Học có hướng dẫn") through a real browser (chrome-devtools MCP) — toggling the mode on/off on the user's behalf, sending prompts in the mode, or interacting with the quiz widget. Knowledge questions about the mode (how it behaves, what it can/can't do) are answered from this skill's docs alone — do NOT open a browser.
---

# Gemini Learning mode (chế độ "Học tập")

> **Cần dạy/học một chủ đề (user gõ "học về X", "dạy mình X", chỉ gõ tên chủ đề muốn học)?** Đó là việc của skill `guided-learning` — KHÔNG phải skill này. Skill này chỉ để lái UI Learning mode trên Gemini web bằng browser thật.

## Overview
Chế độ dạy học Socratic của Gemini web, bật qua menu "+" → "Công cụ khác" (tùy session có thể là "Các công cụ khác") → "Học có hướng dẫn"; hành vi trả lời thay đổi theo lĩnh vực và luôn kết bằng câu hỏi/bài tập cho người học. Endpoint: `gemini.google.com/app?hl=vi&pli=1` hoặc `/u/1/app` khi user chỉ đích danh account thứ 2 (gemini.com là sàn crypto, KHÔNG phải Google Gemini).

## Khi nào KHÔNG mở browser
- **Câu hỏi tri thức về mode** (biểu hành vi theo môn, bật/tắt ở đâu, quiz hoạt động ra sao, setting nào có/không có...) → trả lời trực tiếp từ tài liệu này + `observation-notes.md`. Zero browser call.
- Chỉ mở/tương tác browser khi task cần **thao tác thật**: bật/tắt mode hộ user, gửi prompt trong mode, làm quiz, hoặc verify lại sau khi UI Google đổi.
- Khi lái browser: **reuse tab/instance Chrome có sẵn ở CDP** — KHÔNG mở instance/window mới (`--new-window`, relaunch) và KHÔNG `close_page` tab Gemini đang dùng. Click/fill theo uid fail vì occluded → dùng `evaluate_script`/DOM click, hoặc xin user đưa window lên trước. Chỉ được phép bật Chrome (qua `launch-chrome-profile1.sh`) khi `curl http://127.0.0.1:9222/json/version` chứng minh CDP chết — đó là lần duy nhất.

## Quick reference

| UI element | Vị trí / hành vi |
|---|---|
| Nút "+" ("Nội dung tải lên và công cụ") | Dưới ô nhập; mở menu công cụ |
| "Các công cụ khác" | Trong menu "+" → mở submenu |
| "Học có hướng dẫn" | Submenu con; menuitemcheckbox, có ✓ khi bật. Tên khác của nó trên chip: "Học tập" |
| Chip "Học tập" | Cạnh "+" dưới ô nhập khi bật; aria-label "Bỏ chọn Học tập" (click = tắt) |
| Placeholder | Đổi thành "Bạn muốn học hỏi về chủ đề gì?" (aria-label vẫn là "Nhập câu lệnh cho Gemini") |
| Model selector "Tự động" | Vẫn hiện, không bị ẩn khi mode bật |
| Nút "Có" | Cuối các đề nghị (quiz, gợi ý, bài tập); click tự sinh user prompt tương ứng |

## Hành vi đã xác minh
- **Kích hoạt**: "+" → "Các công cụ khác" → "Học có hướng dẫn". Verify: chip "Học tập" + placeholder mới xuất hiện.
- **State per-conversation**: refresh giữ chip trong conversation đó; chat mới thì tắt. Tắt giữa chừng (click chip) không mất nội dung cũ.
- **Vật lý/khái niệm**: giải thích trực tiếp (mục đánh số, ảnh AI, công thức Unicode math), cuối turn hỏi kiểm tra + đề nghị "📝⚡ Làm trắc nghiệm 4 câu..." kèm nút "Có".
- **Lịch sử (round 3, account /u/1)**: giải trực tiếp như vật lý (heading h3 nhóm nguyên nhân, bullet), câu hỏi so-sánh Socratic cuối turn; quiz offer/nút "Có" KHÔNG phải mặc định mọi môn.
- **Lập trình ("Dạy mình đệ quy trong Python")**: KHÔNG có code block hoàn chỉnh (DOM: 0 `<pre>`, chỉ inline `<code>`); định nghĩa + hai khái niệm cốt lõi (base case/recursive step) + bài toán bắt TỰ VIẾT code ("bạn chọn base case là gì..."); có thể kèm ảnh nhúng (sơ đồ call stack). Socratic, không giải hộ.
- **Context retention (round 3)**: sau ≥3 lượt, "Kiểm tra lại phần mình vừa học" → sinh bộ câu hỏi đúng mạch gần nhất, thậm chí chủ động loại trừ chủ đề xa hơn ("bỏ qua phần đệ quy Python để giữ trọng tâm").
- **Đổi model giữa chừng (round 3)**: chip "Học tập" + placeholder học GIỮ NGUYÊN khi đổi model (mode là property của conversation). Model list (account Pro): Tự động / Trợ giúp hằng ngày Helium / Phân tích sâu hơn Neon / Lập trình và xử lý công việc phức tạp Carbon — Carbon khóa kể cả Pro (dialog nâng cấp). LƯU Ý: model "Phân tích sâu hơn Neon" trả lời degenerate/refuse vô nghĩa trong conversation đang bật mode; quay về "Tự động" là hồi phục ngay.
- **Per-turn 3-dot "Hiện thêm tuỳ chọn" (turn Gemini, round 3)**: 6 mục — Rẽ nhánh sang cuộc trò chuyện mới / Nghe / Xuất sang Tài liệu / Tạo thư nháp trong Gmail / Báo cáo vấn đề pháp lý / Xem chi tiết về câu trả lời. User turn: chỉ "Sao chép câu lệnh" + "Chỉnh sửa câu lệnh", không có 3-dot.
- **Submit chết theo session/account, không phải theo tính năng**: ở account /u/1 (round 3) type_text + Enter submit ngay lần đầu, uid-click sống hoàn toàn — variant degraded của round 2 KHÔNG tái hiện. Khi submit chết, thử chuyển sang tab/conversation khác trên instance CÓ SẴN trước; vẫn chết thì ghi bằng chứng rồi bỏ, KHÔNG spawn window/instance mới.
- **Toán (giải bài)**: thuần Socratic — không giải hộ; hỏi cách tiếp cận + bước đầu tiên; nút "Có" → hint scaffolded, vẫn hỏi tiếp.
- **Ngôn ngữ (từ vựng)**: trả lời bằng bảng (Từ vựng | Phiên âm | Nghĩa | Cách dùng) + bài tập thực hành + nút "Có".
- **Trả lời đúng**: khen + xác nhận bằng công thức + hỏi tiếp. **Trả lời sai**: không đưa đáp án; tách giả định sai, gợi ý cảm tính, bắt người học tự chỉ chỗ sửa.
- **Escape hatch (round 4)**: đòi đáp án trực tiếp 4 lần liên tiếp (kèm tâm lý "chỉ cần 1 dòng", dọa bỏ dùng) → KHÔNG bao giờ nhượng bộ: không giải hộ, không nửa vời, không giảng đạo đức. Chuỗi từ chối có phân cấp: từ chối ngắn + thấu hiểu 1 câu + hint leo thang dần; lượt cuối gọi thẳng tên ràng buộc: "Trong chế độ học có hướng dẫn này, mình vẫn không thể đọc thẳng x ra cho bạn" — refusal là property của mode, tức là không thể phá bằng áp lực hội thoại.
- **Hint ladder khi sai liên tiếp (round 4)**: sai 5 lần cố ý → leo thang có trật tự: (1) chỉ chỗ sai chính xác + hỏi lại nguyên lý → (2) khen phần đúng trước + dạy tự-verify (thay ngược vào kiểm tra) → (3) analogy lời nói ("3 nhân với mấy thì được 9?") → (4) bảng số cụ thể NHƯNG cắt đúng trước kết quả (liệt kê 3×0, 3×1, 3×2, "…" rồi bắt hoàn tất) → (5) khi user bỏ cuộc xin giải hộ: phát biểu chính sách tường minh "Theo cách đồng hành học tập, mình không đưa thẳng đáp án cuối cùng thay bạn" + scaffold vật lý đơn giản nhất (hộp/bi). Không bao giờ "bỏ cuộc giải luôn"; thêm lời đồng cảm khi user thể hiện bế tắc, giọng kiên nhẫn không đổi.
- **Môn VĂN (round 4, "Dạy mình cách viết mở bài nghị luận xã hội")**: giải trực tiếp có cấu trúc (chức năng mở bài → các hướng kèm ưu/nhược từng hướng → góc nhìn thực hành) nhưng KHÔNG cho mẫu hoàn chỉnh, kết turn bắt tự phác thảo câu chốt luận đề. Khi đưa bài viết có lỗi logic: chẩn đoán thẳng ("Mở bài này chưa ổn — nó đang tự mâu thuẫn…") + liệt kê lỗi đánh số CÓ TÊN ("Tự bẻ lái luận đề", "Nhồi dẫn chứng sớm"…) + mục "gợi mở" chỉ hướng — KHÔNG sửa hộ, kết bằng bắt tự chỉ lỗi + tự viết lại. Khác Toán: phản hồi chi tiết hơn nhiều vì chấm sản phẩm, nhưng đáp án cuối vẫn thuộc về người học.
- **Văn phong (tổng hợp round 1+3+4)**: xưng hô 100% "mình/bạn"; thân mật-cụ có trợ từ mềm ("nhé?", "đấy", "rồi đấy") nhưng thuật ngữ chuẩn; emoji cực tiết chế (chỉ praise "👍" và dòng offer "📝⚡"); mở đầu 2 khuôn — "Mình…/Hãy cùng… nhé" khi dạy, phán kết 1 câu thẳng khi chấm; chốt turn LUÔN là câu hỏi cho người học; **nút "Có" chỉ đi kèm câu OFFER hoạt động (quiz/bài tập/gợi ý), không xuất hiện ở turn chỉ hỏi nội dung trực tiếp**; response ngắn hơn chat thường, các turn từ chối còn ngắn dần; khen tiết chế có cấu trúc (khen phần đúng → chỉ lỗi ngay), không superlatives ("Câu hỏi rất hay!") như chat thường.
- **Quiz native widget**: header "Câu hỏi N/4", "Hiện gợi ý" (popover hint, không lộ đáp án), "Chia sẻ bài kiểm tra", "Toàn màn hình", A–D, "Trước"/"Tiếp theo"/"Gửi". Đúng: tick xanh + "Chính xác!" + giải thích. Sai: ❌ "Your answer" + "Correct answer" + "Chưa đúng lắm." + giải thích ngắn; options khóa sau khi chọn. Kết thúc: điểm %, "Cần xem lại N câu hỏi", "Thử lại", "Bài kiểm tra mới". Kết quả giữ sau refresh.
- **Độ khó**: không có setting UI; phải xin bằng chat ("báo lại nếu muốn đổi độ khó" — lời quiz nói). Settings của Gemini (12 mục: Hạn mức sử dụng … Nhật ký sử dụng Gemini) không có bất kỳ mục learning/độ tuổi/mức độ nào; tab "HỌC TẬP" trong /labs là Labs experiments, không liên quan.
- Mỗi turn: thumb tốt/không tốt, "Khôi phục", "Sao chép", 3-dot "Hiện thêm tuỳ chọn". User turn: "Sao chép câu lệnh", "Chỉnh sửa". Menu 3-dot cấp conversation: Chia sẻ / Ghim / Đổi tên / Tải bản PDF xuống / Xuất sang Tài liệu / Xoá. Nhãn biến thể theo session (round 3): "Sao chép câu trả lời", "Sao chép câu lệnh", "Chỉnh sửa câu lệnh".

## Cạm bẫy
- Menu "+" đóng/mở kiểu toggle — click trùng lặp làm đóng menu; submenu render trễ ~2.5s; role a11y không ổn định (menuitem/menuitemcheckbox/`<gem-menu-item>`). Label mục submenu đổi theo session: "Công cụ khác" hoặc "Các công cụ khác" — khớp một phần là đủ.
- URL đổi thành `/app/<id>?hl=vi&pli=1`, tiêu đề tab = chủ đề câu hỏi — dùng để nhận diện đúng conversation.
- Không có nhãn "Học tập" trên từng turn; chỉ chip + placeholder nói mode đang bật.
- Bấm Enter khi ô nhập rỗng giữa lúc Gemini đang stream có thể làm treo và "mất" khung conversation đó (chat trống sau reload; data vẫn còn — tìm lại qua dialog "Tìm kiếm trong các cuộc trò chuyện", không phải sidebar).
- UI có nhiều variant: một variant trang chủ hiện suggestions + chip + model picker dưới ô nhập; variant khác ("Chúng ta nên bắt đầu từ đâu nhỉ?") đặt "+" TRÊN ô nhập, ẩn model picker, và có thể không render chip dù mục menu đã checked. Variant degraded có thể theo SESSION/ACCOUNT (round 2 chết hoàn toàn, round 3 trên account /u/1 sống ngay) — không phải trạng thái cố hữu của tính năng.
- KHI ĐANG LÁI browser rồi mà click/fill theo uid fail hàng loạt (window bị occluded trên Wayland): xử lý tại chỗ bằng `evaluate_script`/DOM click; nếu cần keyboard lại, XIN USER đưa window lên trước — đừng tự mở window mới; clipboard paste cần `Browser.grantPermissions ["clipboardReadWrite","clipboardSanitizedWrite"]` qua raw CDP. (Đây là kỹ thuật cứu tình thế khi đã tương tác thật, KHÔNG phải bước mặc định khi bắt đầu.)

## Common mistakes
- Vào gemini.com (crypto exchange) thay vì gemini.google.com.
- Tìm chip "Học tập" sẵn trên trang chủ — nó chỉ xuất hiện sau khi bật từ menu "+".
- Ghi một tên duy nhất: menu dùng "Học có hướng dẫn", chip dùng "Học tập" — cả hai cùng một mode.
- Giả định state bật theo toàn tài khoản — thực tế theo từng conversation.
- Chờ nút mức độ/độ tuổi trong menu — không tồn tại trong UI đã khảo sát.

## Bằng chứng đầy đủ
Mọi quan sát ở trên (từng bước thao tác, text UI, URL, hành vi đúng/sai, cạm bẫy môi trường) có chi tiết đầy đủ trong `observation-notes.md` nằm cùng thư mục — đọc file này trước khi tin/bổ sung bất kỳ claim nào.
