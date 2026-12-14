"""Mô-đun [4] — Định tuyến 5 model Gemini, cắt khối `SKILL.md` & bật thị giác kệ ảnh (`harness/agent/router.py`)."""
from __future__ import annotations

from harness.runtime.models_catalog import cheapest_chat_model
from harness.runtime.types import ModelRoute, Snapshot, StepContext


def _infer_context_id(snapshot: Snapshot) -> str | None:
    """Suy `context_id` thuần từ nhãn WAI-ARIA & văn bản trên trang (không dùng `screen_index`)."""
    refs = snapshot.get("refs") or []
    img_count = sum(1 for r in refs if r.get("role") == "img")
    if img_count >= 4:
        return "muc_luc"

    parts = [str(snapshot.get("text") or "")]
    for r in refs:
        parts.append(str(r.get("name") or ""))
        parts.append(str(r.get("region") or ""))
    joined = " ".join(parts).casefold()

    if any(r.get("autocomplete") == "one-time-code" for r in refs) or any(
        k in joined for k in ("thu ngân", "đặt cọc", "thanh toán", "khay ví", "sổ giao dịch")
    ):
        return "thu_ngan"
    if any(k in joined for k in ("khí áp", "bao gói", "quy chế", "tủ kính")):
        return "khi_ap"
    if any(k in joined for k in ("mục lục", "hộp khóa đồng", "cận cảnh ấn bản", "ngăn thẻ đồng", "giá trưng bày")):
        return "muc_luc"
    if any(r.get("input_type") == "password" for r in refs) or any(
        k in joined for k in ("tiền sảnh", "kiểm thẻ", "phiếu hẹn", "mã thành viên")
    ):
        return "tien_sanh"
    return None


def select_model(snapshot: Snapshot, ctx: StepContext) -> ModelRoute:
    """Chọn model Gemini từ `harness/runtime/config/models_allowed.json`, khối `context_id` và cờ thị giác `use_visual_decision`.

    Kiểm nhanh riêng tệp này (Quick Unit Test):
      python -m pytest -q tests/public -k Router   # $0, kiểm định tuyến model & không đếm screen_index

    Bản nền đang chạy (Naive Baseline):
      Luôn trả về model chat rẻ nhất (`cheapest_chat_model()`) với `reasoning_effort="low"`,
      `use_visual_decision=False`, `send_image=False`, `context_id=None`. Nhờ vậy bản nền chạy `--live`
      rất rẻ (theo đơn giá thấp nhất trong `harness/runtime/config/models_allowed.json`) nhưng sẽ bị "mù chữ" ở Phòng Kệ 6 Ảnh (không bật `gemini-decision-1`) và gửi trọn
      `SKILL.md` ở mọi bước.

    Tiêu chí kiểm chứng (Verification Criteria):
      - Tên `model` PHẢI nằm trong 5 model chat của `harness/runtime/config/models_allowed.json` (tuyệt đối không
        gán `gemini-decision-1` vào khóa `"model"` — công cụ thị giác chỉ bật qua `use_visual_decision=True`).
      - Không rẽ nhánh theo `screen_index` hay `step_index` (thứ tự phòng đảo giữa Đề 1 / Đề 2 / Đề ẩn).
      - Phát hiện kệ ảnh có nhiều `role="img"` thiếu mô tả chi tiết bìa sách để bật `use_visual_decision=True`.

    [Lựa chọn kiến trúc · Architecture Choice]:
      Cân bằng giữa chất lượng suy luận (`A`, `S`) và chi phí chuẩn (`E`, thưởng `+5` khi `T <= 0,5 × T₀`):
      chọn bậc model nào cho bước đọc chữ thường vs bước đối soát thu ngân/quy chế phức tạp, mức
      `reasoning_effort`, và có cắt `context_id` trong `harness/SKILL.md` để giảm ~50% token hay không.
    """
    refs = snapshot.get("refs") or []
    img_refs = [r for r in refs if r.get("role") == "img"]
    has_alert = bool(snapshot.get("alerts"))
    has_invalid = any(bool(r.get("aria_invalid")) for r in refs)
    has_otp_input = any(r.get("autocomplete") == "one-time-code" for r in refs)
    failures = int(ctx.get("consecutive_failures") or 0)
    upgrade_requested = bool(ctx.get("weak_requested_upgrade"))
    context_id = _infer_context_id(snapshot)

    if len(img_refs) >= 4:
        return {
            "model": cheapest_chat_model(),
            "reasoning_effort": "none",
            "max_output_tokens": 500,
            "temperature": None,
            "send_image": True,
            "use_visual_decision": True,
            "context_id": "muc_luc",
            "subgoal": "đối chiếu kệ ấn bản nhiều ảnh bằng công cụ thị giác",
            "reason": "phát hiện lưới >= 4 ảnh role=img cần kênh thị giác",
        }

    if failures >= 2 or upgrade_requested:
        return {
            "model": "gemini-3.8-flash",
            "reasoning_effort": "medium",
            "max_output_tokens": 1000,
            "temperature": None,
            "send_image": False,
            "use_visual_decision": False,
            "context_id": context_id,
            "subgoal": "gỡ lỗi sau thất bại liên tiếp hoặc yêu cầu nâng bậc",
            "reason": "nâng bậc lên gemini-3.8-flash khi gặp lỗi lặp lại",
        }

    form_controls = sum(1 for r in refs if r.get("role") in ("combobox", "textbox"))
    if has_alert or has_invalid or has_otp_input or (context_id in ("khi_ap", "thu_ngan") and form_controls >= 2):
        return {
            "model": "gemini-3.5-flash-lite",
            "reasoning_effort": "low",
            "max_output_tokens": 800,
            "temperature": None,
            "send_image": False,
            "use_visual_decision": False,
            "context_id": context_id,
            "subgoal": "xử lý biểu mẫu nhiều ràng buộc hoặc cảnh báo",
            "reason": "bước rủi ro cao/cảnh báo dùng model cân bằng gemini-3.5-flash-lite",
        }

    if context_id in ("khi_ap", "thu_ngan"):
        return {
            "model": "gemini-3.1-flash-lite",
            "reasoning_effort": "low",
            "max_output_tokens": 600,
            "temperature": None,
            "send_image": False,
            "use_visual_decision": False,
            "context_id": context_id,
            "subgoal": "đọc quy chế hoặc thông tin thu ngân",
            "reason": "bước đọc tài liệu/quy chế dùng gemini-3.1-flash-lite",
        }

    return {
        "model": cheapest_chat_model(),
        "reasoning_effort": "none",
        "max_output_tokens": 500,
        "temperature": None,
        "send_image": False,
        "use_visual_decision": False,
        "context_id": context_id,
        "subgoal": "điều hướng và đọc nhãn cơ bản",
        "reason": "bước đơn giản ưu tiên model chat rẻ nhất",
    }
