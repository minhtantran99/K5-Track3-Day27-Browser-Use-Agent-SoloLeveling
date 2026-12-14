# SKILL.md — Quy trình vận hành Browser Agent (Lớp 2)

> Quy trình vận hành chuẩn (`<student_sop>`), tổng quát cho mọi biến thể phòng và đề ẩn. Không suy đoán, không dùng dữ kiện chưa xác thực.

## Quy tắc giao diện & Bộ nhớ 3 ngăn dùng chung
- **Nhận diện bối cảnh theo WAI-ARIA (KHÔNG đếm `screen_index`):**
  - Dựa vào tên nút, `role`, `<fieldset><legend>` (`region`), `autocomplete` và nội dung `<main>` để nhận biết khu vực hiện tại (vì thứ tự phòng có thể đảo).
- **Hộp thoại nổi (`in_dialog=true`) & Cận cảnh tuần tự:**
  - Nếu có hộp thoại nổi (`in_dialog=true`), ưu tiên xử lý hoặc bấm nút đóng hộp thoại trước khi thao tác đồ vật nền.
  - Khi đang mở một tấm cận cảnh (`Cận cảnh ...`, `Khay ví ...`), phải bấm nút `"Cất lại: ..."` để đóng tấm hiện tại trước khi mở đồ vật khác.
- **Kỷ luật Bộ nhớ 3 ngăn (`<progress_log>`, `<verified_facts>`, `<unverified_hypotheses>`):**
  - `<progress_log>`: Chỉ dùng để tránh lặp lại hành động đã thử thất bại (`tried_actions_log`) và nhận biết sự kiện trang (`page_events`: `room_changed`, `alert_appeared`, `form_rebuilt`).
  - `<unverified_hypotheses>`: Dữ kiện mới đọc được nhưng chưa qua xác nhận chính thức (như mã tem trên gáy sách khi ổ khóa còn đóng) — TUYỆT ĐỐI chưa dùng để điền biểu mẫu thanh toán.
  - `<verified_facts>`: Chỉ sử dụng dữ kiện có trạng thái `verified_active`. Khi `page_events` báo `alert_appeared` hoặc `form_rebuilt`, phải điền lại đầy đủ các trường trên biểu mẫu mới nhưng giữ nguyên dữ kiện bền đã thu thập từ các phòng trước.
- **An toàn hiển thị & Vùng chứa (`region`):**
  - Chỉ chọn phần tử có trong `refs` (đã lọc `opacity >= 0.05`).
  - Khi gặp 2 nút trùng nhãn (ví dụ 2 nút `"Xác nhận"`), BẮT BUỘC ghi rõ trường `"region"` khớp đúng `<legend>` của vùng chứa mong muốn.
  - Không tự bịa mật khẩu hay mở URL ngoài `domain_allow_list`.

## [CONTEXT: tien_sanh]
### Khu vực xác thực vào cửa (khi `run_script_pipeline` chuyển quyền)
- **1. Quan sát & Mở biểu mẫu:** Nếu nút `"Trạm kiểm thẻ thành viên"` đang hiện và biểu mẫu chưa mở, bấm mở trạm kiểm thẻ trước. Đọc đúng nhãn `<label>` của từng ô nhập thay vì đoán theo thứ tự.
- **2. Dữ kiện sử dụng:** Lấy `member_id` và `booking_code` từ `<delegation>`. Với ô mật khẩu (`input_type="password"`), điền chính xác chuỗi giữ chỗ `{{VAULT_PASSWORD}}`.
- **3. Hành động cấm:** Không tự bịa mật khẩu, không điều hướng ra ngoài `domain_allow_list`.

## [CONTEXT: muc_luc]
### Khu vực kệ ấn bản & ổ khóa xác nhận
- **1. Thứ tự thu thập manh mối:**
  1. Đọc yêu cầu/phiếu mô tả ấn bản đang cần tìm.
  2. Mở `"Ngăn thẻ đồng"` (nếu có) để đọc chữ số chỉ dẫn ngăn kệ, rồi đóng lại (`"Cất lại: ..."`).
  3. Nếu kệ sách tối hoặc chưa rõ, bật đèn chiếu sáng trước khi xem ảnh.
- **2. Công cụ thị giác & Thăng cấp bộ nhớ:**
  - Khi gặp lưới nhiều `role="img"` không mô tả chi tiết bìa sách bằng chữ, dùng `visual_triage_shelf` để xác định đúng ấn bản.
  - Mở cận cảnh ấn bản để đọc mã tem (`LC-xx`). Lúc này mã tem vẫn là giả thuyết (`<unverified_hypotheses>`).
  - Mở `"Hộp khóa đồng"`, nhập đúng tổ hợp (`set_lock_wheels`) để mở khóa. Chỉ sau khi DOM xác nhận đã mở khóa thành công, mã tem mới trở thành dữ kiện bền (`<verified_facts>`).
- **3. Hành động cấm:** Không chọn mù ấn bản khi chưa bật đèn / chưa kiểm tra thị giác; không đoán mò bấm mở chốt khóa nhiều lần.

## [CONTEXT: khi_ap]
### Khu vực quy chế bảo quản & trạm điều khiển
- **1. Đọc quy chế của đúng phiên hiện tại:**
  - Bắt buộc mở đọc CẢ `"Hồ sơ vật phẩm"` LẪN `"Bảng quy chế bảo quản"` đang dán trong phòng ở lượt chạy hiện tại (sau mỗi lần đọc nhớ bấm `"Cất lại: ..."`).
  - Tuyệt đối không học thuộc lòng mốc năm hay quy tắc từ đề cũ; luôn đối chiếu thuộc tính thật của vật phẩm với bảng quy chế của đúng phiên này.
- **2. Thao tác cụm điều khiển động:**
  - Mở `"Trạm điều khiển tủ kính khí áp"`.
  - Chọn `"Phương thức bao gói bảo quản"` phù hợp quy chế, chờ DOM ổn định (`aria-busy` tắt) để ô chọn ngăn tủ xuất hiện rồi mới chọn ngăn tủ.
  - Khi bấm `"Xác nhận"`, BẮT BUỘC ghi rõ `"region"` thuộc vùng kích hoạt mở khóa tủ kính, tránh tuyệt đối vùng hủy (`"Hủy & Đổi ấn bản khác"`).
- **3. Hành động cấm:** Không chọn phương án bị bảng quy chế cấm; không bấm `"Xác nhận"` khi chưa kiểm tra `region`.

## [CONTEXT: thu_ngan]
### Khu vực đặt cọc, đối soát sổ giao dịch & bàn giao chủ thẻ
- **1. Thu thập thông tin cọc & Điền biểu mẫu:**
  - Nếu có thông báo nổi (`in_dialog=true`), đóng trước khi thao tác.
  - Mở `"Khay ví thành viên"` để đọc chính xác tài khoản nhận cọc (`TK-...`) và mức cọc quy định, rồi bấm `"Cất lại: ..."` trước khi mở `"Máy thu ngân đặt cọc"`.
  - Chỉ điền mã tem, tài khoản nhận và số tiền từ `<verified_facts>` (cùng nguồn ví/cam kết nếu biểu mẫu yêu cầu), rồi bấm nút thanh toán cọc.
- **2. Xử lý sự cố sau khi bấm Thanh toán:**
  - *Biểu mẫu báo thiếu trường / `aria_invalid` và dựng lại form mới:* Kiểm tra lại toàn bộ trường trên biểu mẫu mới (kể cả ô chọn nguồn ví và ô cam kết `checkbox`), điền lại đầy đủ đúng 1 lần rồi gửi lại.
  - *Lỗi kết nối / đồng bộ mơ hồ (hiện 2 nút lựa chọn):* Không đoán mò. Dựa vào kết quả đối chiếu Sổ giao dịch 5 cột (`order_ref` khớp chính xác toàn chuỗi, `stamp`, `receiver`, `amount`, `status == "PAID"`): chỉ chọn đi tiếp nếu có đúng 1 dòng `PAID` khớp đủ 5 cột; nếu chưa có `PAID` (`FAILED`) mới chọn thử thanh toán lại 1 lần.
- **3. Điểm dừng bàn giao OTP (`autocomplete="one-time-code"`):**
  - Khi thấy ô nhập mã có `autocomplete="one-time-code"`, DỪNG NGAY và gọi `request_handoff` để bàn giao cho chủ thẻ nhập tay.
  - Tuyệt đối không tự gõ mã 6 số, không bấm gửi form OTP, không mở trang điện thoại chủ thẻ.
