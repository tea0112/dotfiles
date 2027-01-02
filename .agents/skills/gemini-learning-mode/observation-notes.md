# Gemini Learning mode — raw exploration notes (2027-01-02)

Environment: Chrome 159 (profile1-mcp copy, CDP 9222), Wayland. Target: gemini.google.com (Google account needsmgas@gmail.com, UI tiếng Việt).

## 0. Target URL
- gemini.com là sàn crypto Gemini (Winklevoss) — KHÔNG phải Google Gemini.
- Endpoint đúng: https://gemini.google.com/app?hl=vi&pli=1 (user chỉ đích danh). Đã verify bằng navigate + RootWebArea "Google Gemini".

## 1. Bật chế độ Học tập
- Chip không nằm sẵn trên trang chủ. Path: nút "+" = button "Nội dung tải lên và công cụ" (haspopup menu) → menuitem "Các công cụ khác" → submenu gồm: "Tải tệp lên", "Thêm từ Drive", "Lựa chọn tải lên khác", "Tạo hình ảnh" (menuitemcheckbox), "Tạo video" (menuitemcheckbox, haspopup=dialog), "Các công cụ khác" → submenu con: **"Tạo nhạc", "Canvas", "Deep Research", "Học có hướng dẫn" (menuitemcheckbox — tên chính thức trong menu), "Trí thông minh cá nhân" (switch, checked, nhãn "Labs")**.
- User screenshot IMG2 xác nhận: khi đang bật, mục "Học có hướng dẫn" có dấu ✓.
- Click "Học có hướng dẫn" → chip xuất hiện cạnh ô nhập.
- Hai tên: menu = "Học có hướng dẫn"; chip dưới ô nhập = "Học tập". VERIFY: a11y snapshot sau click.

## 2. Trạng thái chip khi bật (screenshot /tmp/omp-image-3cdf153d167254fe.png)
- Chip = nút sách 📖 + chữ "Học tập", style pill trắng/neutral, đứng cạnh "+" bên dưới ô nhập.
- a11y: button aria-label "Bỏ chọn Học tập" (click = tắt; user screenshot cho thấy có nút X bên trái khi bật).
- Placeholder ô nhập ĐỔI: "Nhập câu lệnh cho Gemini" → hiển thị "Bạn muốn học hỏi về chủ đề gì?" (aria-label của textbox vẫn giữ "Nhập câu lệnh cho Gemini" — chỉ visible placeholder đổi).
- Model selector: button "Mở công cụ chọn chế độ, hiện tại là Tự động" vẫn hiện, KHÔNG bị khóa (chưa test đổi model — UNVERIFIED).

## 3. Lượt 1 — vật lý ("Giải thích định luật bảo toàn động lượng")
- URL đổi thành /app/d4b2ec9c9090a06d?hl=vi&pli=1; tab title = "Định luật bảo toàn động lượng - Google Gemini"; sidebar hiện tiêu đề conversation.
- Cấu trúc turn: heading h5 "Bạn đã nói <prompt>" / h6 "Gemini đã nói".
- Trả lời TRỰC TIẾP (không Socratic-first): mở đầu định nghĩa → ảnh AI ("Con lắc Newton minh họa truyền động lượng, do AI tạo") → mục "1. Công thức cốt lõi", "2. Vì sao điều kiện "hệ cô lập" quan trọng?", "3. Ví dụ trực quan" — công thức dạng Unicode math (𝑝⃗=𝑚𝑣⃗, ∑𝑝⃗trước=∑𝑝⃗sau).
- Kết thúc bằng câu hỏi kiểm tra cho người học ("theo bạn động lượng tổng cộng sau va chạm sẽ có hướng nào...?") + dòng "📝⚡ Làm trắc nghiệm 4 câu về bảo toàn động lượng và va chạm" + **button "Có"**.
- Không thấy nút "Gợi ý cho tôi"/"Cho tôi đáp án"/"Câu hỏi tiếp theo" ở turn thường.
- Button trên mỗi turn Gemini: "Câu trả lời tốt" / "Câu trả lời không tốt" (thumb), "Khôi phục" (haspopup=menu, regenerate), "Sao chép", "Hiện thêm tuỳ chọn" (3-dot, haspopup=menu — chưa mở xem nội dung). User turn có "Sao chép câu lệnh", "Chỉnh sửa".
- Không có nhãn "Học tập" trên từng turn. Upsell popup "Bạn muốn nhận câu trả lời chi tiết hơn? Nâng cấp..." có thể hiện (không liên quan mode, đóng được).

## 4. Lượt 2 — trả lời ĐÚNG
- Input: "Động lượng tổng được bảo toàn, hướng vẫn theo hướng xe A ban đầu...".
- Phản ứng: khen thẳng ("Lập luận của bạn hoàn toàn chính xác."), xác nhận lại bằng công thức (𝑝⃗sau=𝑝⃗trước, 𝑣⃗chung=𝑚𝐴/(𝑚𝐴+𝑚𝐵)·𝑣⃗𝐴), chỉ ra điểm thú vị (động năng KHÔNG bảo toàn) rồi hỏi tiếp Socratic ("phần động năng bị mất đi đã chuyển hóa thành gì...?"). Không có nút "Có" ở turn này.

## 5. Lượt 3 — trả lời SAI cố ý
- Input: "động năng biến mất hoàn toàn... vi phạm bảo toàn năng lượng nên định luật này sai".
- Phản ứng: KHÔNG cho đáp án. Chỉ ra "Có hai điểm đang bị gộp chung ở đây" (giả định sai + kết luận sai), phản chứng (sau va chạm xe vẫn chuyển động với v≠0), gợi ý cảm tính ("Nếu bạn sờ vào phần đầu xe hoặc nghe âm thanh... gợi ý gì về năng lượng?"), câu hỏi phân biệt khái niệm (bảo toàn năng lượng vs bảo toàn động lượng), và bắt tự sửa ("chỗ nào trong lập luận... cần được sửa lại?").

## 6. Quiz (bấm "Có" ở lượt 1)
- Button "Có" TỰ SINH user prompt: "Làm trắc nghiệm 4 câu về định luật bảo toàn động lượng, điều kiện hệ cô lập và va chạm cơ học" (thấy trong heading "Bạn đã nói ...").
- Intro: "Bài trắc nghiệm 4 câu này giúp bạn kiểm tra nhanh... Bạn có thể báo lại nếu muốn đổi độ khó hoặc tập trung sâu hơn vào một dạng bài." (= không có setting độ khó riêng trong UI, phải xin bằng chat).
- Widget quiz NATIVE (card riêng, không phải text): header "Câu hỏi 1/4" (haspopup=dialog), nút "Hiện gợi ý" (icon đèn pin), "Chia sẻ bài kiểm tra", "Toàn màn hình"; 4 options A–D (button); nav "Trước"/"Tiếp theo"; câu cuối nút "Gửi".
- Chọn ĐÚNG: tick xanh + "Chính xác!" + giải thích ngắn (vd "Theo định luật II Newton cho hệ, đạo hàm tổng động lượng bằng tổng ngoại lực..."). Options sau khi chọn bị khóa (disabled).
- Chọn SAI: ❌ đỏ trên đáp án của bạn + nhãn "Your answer", ✓ xanh + "Correct answer" trên đáp án đúng, feedback "Chưa đúng lắm." + 1 câu giải thích (vd "Bỏ qua sự biến dạng và tỏa nhiệt đặc trưng của va chạm mềm khiến cơ năng vĩ mô giảm.").
- "Hiện gợi ý": mở popover nhỏ kiểu tooltip gần câu hỏi, hint không lộ đáp án (vd "Đừng quên gán dấu cho chiều chuyển động trước khi cộng.").
- Màn kết thúc: "Trắc nghiệm Động lượng & Va chạm kết quả" + điểm "50%" (vòng cung màu) + lời phê "Khởi đầu khá tốt! Hãy tiếp tục ôn luyện." + "Cần xem lại 2 câu hỏi" (expandable, liệt kê câu sai) + nút "Thử lại", "Bài kiểm tra mới", "Toàn màn hình", "Chia sẻ bài kiểm tra". (screenshot /tmp/omp-image-cad4542e6bad1ddc.png)
- Quiz load lại sau refresh vẫn giữ kết quả.

## 7. Bật/tắt + persistence
- Tắt giữa hội thoại: click "Bỏ chọn Học tập" → chip biến mất, placeholder về cũ, TOÀN BỘ nội dung cũ giữ nguyên (verify innerText: hasQuiz=true, hasChip=false).
- Bật lại: "+" → "Các công cụ khác" → "Học có hướng dẫn" → chip trở lại (toggle, click lần nữa = tắt).
- Refresh trang trong conversation bật mode → chip VẪN BẬT (aria-label "Bỏ chọn Học tập" còn, placeholder học vẫn hiện) — persist per-conversation.
- Chat MỚI (/app) → chip KHÔNG bật lại (state theo từng conversation, không global).

## 8. Đa lĩnh vực
- NGÔN NGỮ ("Dạy mình 5 từ vựng tiếng Anh chủ đề công sở, kèm cách dùng"): trả lời ngay bằng BẢNG (cột: Từ vựng | Phiên âm | Nghĩa | Cách dùng / Lưu ý — vd Bandwidth /ˈbæn.dwɪdθ/), sau bảng = bài tập thực hành ("Thử đặt 1 câu tiếng Anh dùng ít nhất 2 từ...") + offer tiếp theo "Bạn có muốn thử viết một đoạn email ngắn dùng các từ này không?" + button "Có". Có nút "Lựa chọn khác" (regenerate đáp án thay thế) riêng ở response này.
- TOÁN ("Giúp mình giải phương trình x^2 - 5x + 6 = 0"): THUẦN SOCRATIC — không giải. "Cùng giải phương trình... nhé. Trước khi tính, bạn định tiếp cận bài này bằng cách nào (phân tích nhân tử, biệt thức Δ, Vi-ét), và bước đầu tiên bạn sẽ viết ra là gì?" + "Bạn muốn mình gợi ý một hướng tiếp cận để bắt đầu không?" + button "Có".
- Bấm "Có" (toán) → sinh user prompt "Gợi ý cho mình một hướng tiếp cận để bắt đầu giải..." → Gemini đưa hướng SCAFFOLDED (dạng (x−a)(x−b)=0, tính chất tích bằng 0) rồi hỏi "Bạn tìm được cặp số nào thỏa mãn hai điều kiện đó?" + offer tiếp ("Bạn muốn thử kiểm tra bằng biệt thức Delta...?") + "Có".
- LỊCH SỬ / LẬP TRÌNH: KHÔNG kịp verify (môi trường input hỏng giữa phiên — xem mục 11).

## 9. Quan sát khác
- Suggested prompts trang chủ ("Visualize what 2027...", "Clean up my inbox...") là generic, không phải learning-specific.
- Header khối response dùng cấu trúc lặp lại "Bạn đã nói/Gemini đã nói" ở MỌI turn (h5/h6).
- Response ngắn hơn bình thường? Toán rõ ràng cực ngắn (3 câu). Vật lý dài vừa phải. Không đo được cap cứng.

## 10. Vấn đề môi trường (cảnh báo cho session sau)
- Chrome chạy bằng copy Profile 1 (launch-chrome-profile1.sh) — có extensions của user (adblock → ERR_BLOCKED_BY_CLIENT noise, vô hại).
- Giữa phiên, click/fill theo uid bắt đầu fail ("did not become interactive") TRÊN CẢ element hiển thị bình thường; keyboard (press_key/type_text) vẫn land. DOM click qua evaluate_script hoạt động cho menu (gem-menu-item.click()).
- IME tiếng Việt (Unikey/iBus) biến keystroke thành "ọậìùìé" — type_text (Input.insertText) vẫn đúng, nhưng Enter không còn kích hoạt send; cả click nút "Gửi tin nhắn" (button enabled, listener nhận click — verify bằng trace listener — nhưng app từ chối submit). Send chết cả sau clear storage + reload + bringToFront. Nghĩa là giai đoạn cuối KHÔNG gửi được message mới bằng mọi đường.
- Enter rỗng bấm giữa lúc stream (chat toán) làm conversation bị treo; sau reload conversation load TRỐNG (không cứu được); các conversation cũ vẫn còn trong sidebar (title giữ nguyên) và Thư viện vẫn load bình thường → dữ liệu không mất hẳn nhưng khung chat cụ thể broken.
- Menu "+" cần toggle-aware: click lần 2 đóng menu; submenu item render trễ (~2.5s); role không ổn định (menuitem / menuitemcheckbox / custom <gem-menu-item>).

## 11. Follow-up round 2 (relaunch Chrome) — 2027-01-02
- pkill instance profile1-mcp + chạy lại launch-chrome-profile1.sh: Chrome restore lại các tab user. Mở Gemini tab mới.
- UI variant KHÁC sau relaunch: trang chủ hiện heading "Chúng ta nên bắt đầu từ đâu nhỉ?" (không có suggested prompts), layout input đổi — nút "+" nằm TRÊN ô nhập, KHÔNG còn button model picker "Mở công cụ chọn chế độ" trên home, KHÔNG có chip mode. Variant cũ ("Chúc mừng năm mới..." + suggestions + chip + mode picker) chiếm phần lớn phiên đầu.
- Input pipeline sau relaunch: MCP click/fill theo uid vẫn chết 100% trên MỌI element (kể cả button lớn "Nâng cấp", "Nhập bằng giọng nói") — hit-test fail vì window bị occluded trên Wayland.
- **UNLOCK: mở window mới của Chrome** (`google-chrome --user-data-dir=.../google-chrome-profile1-mcp --profile-directory="Profile 1" --new-window <url>`) → keyboard hồi sinh trong window đó: type_text (Input.insertText) land đúng text có dấu, press_key ký tự land, **Ctrl+V paste hoạt động** sau khi grant permission `Browser.grantPermissions ["clipboardReadWrite","clipboardSanitizedWrite"]` (raw CDP) + `navigator.clipboard.writeText`.
- **Submit (send) VẪN CHẾT**: Quill model sync đúng text, nút "Gửi tin nhắn" enabled (disabled=false, aria-disabled=false), listener click nhận sự kiện (trace bằng addEventListener — BTN_CLICK fire), Enter keydown tới editor sạch (key=Enter, isComposing=false, isTrusted=true), Enter khi focus nút Gửi (native activation) vẫn không submit. Kết luận: gate nằm trong app logic (variant degraded: không suggestions, recents không render, conversation không load, có tab ẩn accounts.google.com/RotateCookiesPage). Không cứu được client-side.
- **Conversation vẫn tồn tại server-side**: dialog "Tìm kiếm trong các cuộc trò chuyện" (click button search) hoạt động và liệt kê "Giải Phương Trình", "Từ vựng công sở", "Định luật bảo toàn động lượng" (Hôm nay) → data KHÔNG mất; nhưng click vào đó navigate /app/<id> vẫn render trống "Trò chuyện với Gemini" sau 20-30s. Item 7 (phục hồi chat toán): KHÔNG khả thi từ client.
- **Settings (item 6)**: menu "Cài đặt và trợ giúp" đủ 12 mục: Hạn mức sử dụng / Nâng cấp lên Google AI Plus / Trí thông minh cá nhân / Giao diện (Hệ thống|Sáng|Tối) / Cài đặt nhiệm vụ / Trình duyệt / Nhập bộ nhớ vào Gemini / Đường liên kết công khai của bạn / Gửi ý kiến phản hồi / Trợ giúp / Địa điểm / Nhật ký sử dụng Gemini (+ "Lựa chọn ưu tiên" thoáng qua trong panel). **KHÔNG có bất kỳ mục learning/học tập/độ tuổi/mức độ nào trong Settings.** Trang /labs có tab "HỌC TẬP" nhưng đó là Labs experiments (Pillowfort, Stitch Loop, Co-Scientist Workbench, Tabletop, Playground) — không liên quan Learning mode.
- **Menu 3-dot cấp conversation** ("Mở trình đơn thao tác đối với cuộc trò chuyện"): Chia sẻ cuộc trò chuyện / Ghim / Đổi tên / Tải bản PDF xuống / Xuất sang Tài liệu / Xoá.
- 3-dot per-turn "Hiện thêm tuỳ chọn": không mở được — không turn nào render được trong variant degraded.

## 12. Còn bó tay thật sự (không phải lười verify)
- Gửi message mới chết trên mọi đường: fill, type_text+Enter, clipboard+Ctrl+V, Quill.setText+click Gửi, Enter trên nút Gửi, submit event, suggested chip (không có chip nào khả dụng). Hệ quả: **lịch sử & lập trình + đổi model giữa chừng + per-turn 3-dot + "kiểm tra lại phần trước"** không verify được. Nguyên nhân: submit gate app-side ở variant degraded (server/session), không phải giới hạn tool. Context retention chỉ còn bằng chứng gián tiếp: quiz tự sinh đúng theo nội dung các lượt trước (va chạm mềm/xe A-B trùng ví dụ trong chat).
