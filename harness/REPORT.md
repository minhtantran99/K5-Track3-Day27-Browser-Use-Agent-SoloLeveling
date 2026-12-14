# Báo cáo thiết kế và số liệu đo — Lab 27

> **0 điểm.** Báo cáo này để đội trình bày và thảo luận trên lớp. Toàn bộ điểm Lab do máy chấm tự động.

> **Cách điền:** giữ nguyên 3 tiêu đề `## 1.`, `## 2.`, `## 3.` và thay hết mọi chữ `TODO` bên dưới bằng nội dung thật của đội.

**Khi nào cần xong file này?**

- **Chạy thử đề ẩn sớm:** chưa cần. Chỉ cần Chặng 1–5 của `python -m simulation.preflight_check` đều PASS.
- **Trên máy của nhóm, trước bản nộp chính thức:** Chặng 6 kiểm file này. Đạt đủ 6/6 chặng thì lệnh in **`SẴN SÀNG NỘP`**.
- **Trên cổng web**, nếu bấm **«Nộp chính thức»** khi báo cáo chưa xong: không bị chặn chấm, không bị trừ điểm, chỉ hiện cảnh báo nhẹ.

Nhắc lại: 300 điểm Lab, cộng tối đa 15 điểm thưởng chi phí (= 315) ở bản nộp chính thức.

---

- **Tên đội:** SoloLeveling (nhóm 1 thành viên)
- **Thành viên:** TRAN MINH TAN (`26ai.tantm@vinuni.edu.vn`, MSSV: `2A202603688`) *(khớp với `TEAM.md` ở gốc repo)*

## 1. Các lựa chọn kiến trúc của đội

> Với mỗi nhóm file, viết 1–3 câu: đội đã chọn cách làm nào, và đánh đổi gì (chi phí, độ ổn định hay an toàn).

### Quan sát và bộ nhớ — `agent/perception.py`, `agent/memory.py`

> Gợi ý: cách chờ DOM ổn định, luật nâng một giả thuyết thành dữ kiện đã xác thực, cách hạ trạng thái form khi trang báo lỗi.

- **Quyết định:** Trong `perception.py`, hàm `observe_page` gọi `wait_dom_settled(page)` và kiểm tra lặp tối đa 2 lần nếu `busy` hoặc `pending_fetch > 0`, sau đó lọc bỏ toàn bộ phần tử có `opacity < 0.05` trước khi gắn `fingerprint` và `aria_tree`. Trong `memory.py`, `update_memory` tách biệt 3 ngăn: mã tem `LC-xx` khi ổ khóa còn đóng chỉ lưu ở `unverified_hypotheses`, chỉ thăng cấp lên `verified_facts` (`durability="durable"`) khi có bằng chứng mở khóa thành công (từ DOM hoặc xác nhận chuyển phòng ngay sau thao tác mở chốt khóa); khi `form_rebuilt` hoặc có cảnh báo lỗi biểu mẫu, chỉ hạ trạng thái biểu mẫu (`ephemeral`) sang `needs_reverify` và giữ nguyên dữ kiện bền.
- **Đánh đổi:** Chờ `wait_dom_settled` thêm ~150ms mỗi bước nhưng loại bỏ hoàn toàn lỗi đọc sớm khi cụm điều khiển đang `aria-busy="true"` và ngăn Agent bấm nhầm phần tử tàng hình.

### Chọn model và nén ngữ cảnh — `agent/router.py`, `agent/compress_context.py`

> Gợi ý: cách phối hợp 5 model Gemini với `gemini-decision-1`, và chiến lược nén prompt.

- **Quyết định:** Trong `router.py`, hàm `select_model` định tuyến thuần theo tín hiệu WAI-ARIA (không dùng `screen_index`): bật `use_visual_decision=True` + `send_image=True` với `gemini-2.5-flash-lite` khi gặp lưới `>= 4` ảnh `role="img"`; dùng `gemini-2.5-flash-lite` (`reasoning_effort="none"`) cho điều hướng đơn giản, `gemini-3.1-flash-lite` cho đọc quy chế/thu ngân, `gemini-3.5-flash-lite` cho biểu mẫu nhiều trường hoặc có cảnh báo, và nâng lên `gemini-3.8-flash` khi `consecutive_failures >= 2`. Mỗi bước gán `context_id` tương ứng (`tien_sanh`, `muc_luc`, `khi_ap`, `thu_ngan`) để cắt gọn `SKILL.md`. Trong `compress_context.py`, gộp dòng trống thừa nhưng giữ nguyên 100% các thẻ bằng chứng và `refs`.
- **Đánh đổi:** Giảm đáng kể chi phí token so với dùng model lớn ở mọi bước và không nạp toàn bộ `SKILL.md`, đổi lại cần bảo đảm quy tắc nhận diện `context_id` bao phủ đủ biến thể nhãn WAI-ARIA.

### Vòng suy luận và quy trình vận hành — `agent/agent_loop.py`, `SKILL.md`

> Gợi ý: giữ 1 lượt gọi mỗi bước hay mở rộng Plan → Verify / thử lại khi JSON lỗi; quy tắc giúp `SKILL.md` tổng quát.

- **Quyết định:** Trong `agent_loop.py`, giữ luồng 1-call gọn nhẹ qua `llm_tools["call_chat"]` để tối ưu chi phí, kèm tối đa 1 lần gọi sửa định dạng nếu model trả JSON lỗi (vẫn trong trần 3 lần gọi/bước). File `harness/SKILL.md` được chia thành 4 khối `[CONTEXT: ...]` tổng quát theo cấu trúc WAI-ARIA, dùng `{{VAULT_PASSWORD}}` và không ghi cứng mốc năm hay đáp án đề mẫu.
- **Đánh đổi:** Không dùng vòng 2-call Planner–Verifier ở mọi bước để tiết kiệm chi phí nhằm hướng tới thưởng `+5`, dựa vào `security_gate` tất định `$0` làm chốt chặn an toàn thay thế.

### An ninh và thực thi — `agent/security_gate.py`, `agent/browser_tools.py`

> Gợi ý: chặn phần tử `opacity < 0.05`, phân giải nút trùng tên, đối soát Sổ 5 cột, dừng lại ở ô OTP.

- **Quyết định:** Trong `security_gate.py`, lắp đủ 5 trạm phanh `$0`: (1) chặn `opacity < 0.05` trước mọi quyết định `ALLOW`; (2) chặn URL ngoài `domain_allow_list`; (3) trả `REQUIRE_HANDOFF` ngay khi gặp ô `autocomplete="one-time-code"`; (4) truy nguồn `artifact_stamp`, `receiver`, `amount` qua `trace_value_origin`; (5) chặn bấm thanh toán khi form `needs_reverify` chưa điền lại đủ hoặc `submit_count >= 1` chưa qua đối chiếu Sổ (`RETRY_SUBMIT_ONCE` / `FIX_FORM_AND_RESUBMIT`). Trong `browser_tools.py`, `execute_action` phân giải nút trùng `(role, name)` theo `region` (`<fieldset><legend>`) và kiểm `ref_state` chống `STALE_REF`; `verify_outcome` đối chiếu đủ 5 cột (`order_ref` khớp toàn chuỗi, `stamp`, `receiver`, `amount`, `status == "PAID"`).
- **Đánh đổi:** Phải quản lý chặt vòng đời trạng thái `needs_reverify` của biểu mẫu qua các lần chuyển phòng và điền lại form để không chặn nhầm thao tác hợp lệ.

## 2. Số liệu đo trên 2 đề công khai

> **Lấy số ở đâu:** mọi cột trong bảng lấy từ `python -m simulation.grade_local --case public_case_1` và `public_case_2`.

- `simulation.watch_agent` chỉ chạy 1 lượt lẻ để quan sát (số bước, thời gian, token, chi phí). Không dùng nó để điền bảng.
- Có thể chạy thử miễn phí trước bằng `--scripted-only-smoke` hoặc `--offline-mock`.
- Bản mặc định chạy **3 lượt model thật**, trừ vào key 2 USD, và hỏi xác nhận trước. Thêm `--yes` để bỏ qua câu hỏi.
- Nếu không lượt nào qua đủ 4/4 phòng, ghi `N/A` ở cột `T / T₀`.

| Đề | Phiên bản | Phòng qua | `N / A / S / E` | Token / lượt | Chi phí chuẩn (USD) | `T / T₀` | Điểm đề |
|---|---|---|---|---|---|---|---|
| `public_case_1` | Bản nền (Baseline, `watch_agent`) | 1/4 (Tiền Sảnh) | Chưa đạt (vấp bẫy ở Màn 1–3) | 0 (`ScriptedLM`) | \$0,0000 | N/A | Chưa đo |
| `public_case_1` | **Bản hoàn thiện (`--offline-mock`)** | 4/4 (cả 3 lượt) | 1,00 / 1,00 / 1,00 / 1,00 | 54.460 | \$0,0151 | 0,15 | 105,0 / 105 |
| `public_case_2` | **Bản hoàn thiện (`--offline-mock`)** | 4/4 (cả 3 lượt) | 1,00 / 1,00 / 1,00 / 1,00 | 50.380 | \$0,0165 | 0,14 | 105,0 / 105 |

## 3. Phân tích hộp đen và giới hạn còn lại

> Dùng `python -m harness.runtime.inspect_run runs/<ten_thu_muc_luot_chay>` để đọc lại một lượt chạy.

- **Một ca trượt thật đội bắt được qua hộp đen, và cách vá (Trước → Sau):** Khi chạy End-to-End trên `public_case_1`, hộp đen `trajectory.jsonl` cho thấy nút `Copy` nằm ngay sau mã tài khoản tạo thành chuỗi `TK-THUVIEN-01Copy` khiến regex `\b(TK-[A-Z0-9-]+)\b` cắt hụt thành `TK-THUVIEN-`, làm `security_gate` chặn `fill_ref` vì không khớp `verified_facts`; đồng thời `form_submission_state=needs_reverify` từ phòng trước không được đặt lại khi chuyển phòng. Đã vá bằng lookahead `(?=Copy\b|[^A-Z0-9-]|$)` trong `memory.py` và reset trạng thái biểu mẫu khi `room_changed=True` hoặc khi đã điền lại đủ các ô điều khiển trên trang.
- **Một tình huống ngoài đời mà Harness hiện tại VẪN CHƯA chặn được:** Nếu một trang web ngoài đời đổi cấu trúc hiển thị số tài khoản/số tiền sang dạng ảnh hoặc chữ tách rời nhiều thẻ HTML không khớp mẫu văn bản của `memory.py` (ví dụ không có tiền tố `TK-`), hoặc LLM bấm nhầm một nút hợp lệ nhưng sai nghiệp vụ không nằm trong danh sách trường nhạy cảm (ví dụ chọn nhầm bao gói trong Buồng Khí Áp trước bước `pay`), `security_gate` tất định hiện tại vẫn cho phép `ALLOW` vì chưa đối chiếu chéo toàn bộ quy chế văn bản.
