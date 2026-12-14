"""Mô-đun [3] — Chưng cất Bộ nhớ 3 ngăn thuần Python (`harness/agent/memory.py`, 0 cần trình duyệt, 0 import `perception`)."""
from __future__ import annotations

import re
from typing import Any, Mapping

from harness.runtime.memory_schema import ensure_memory_structure
from harness.runtime.types import Snapshot


def _read_page_events(memory: Mapping[str, Any], ctx: Mapping[str, Any] | None = None) -> dict[str, bool]:
    """Đọc 3 cờ chuyển trạng thái DOM khách quan (`room_changed`, `alert_appeared`, `form_rebuilt`)."""
    out = {"room_changed": False, "alert_appeared": False, "form_rebuilt": False}
    prog = memory.get("progress_log")
    sources = [
        memory.get("page_events"),
        prog.get("page_events") if isinstance(prog, Mapping) else None,
        ctx.get("page_events") if isinstance(ctx, Mapping) else None,
    ]
    for src in sources:
        if isinstance(src, Mapping):
            for k in out:
                if src.get(k):
                    out[k] = True
    return out


def _put_unverified(
    memory: dict[str, Any],
    key: str,
    value: str,
    *,
    step: int,
    exact_text: str = "",
    channel: str = "dom_text",
) -> None:
    """Ghi một quan sát/ứng viên CHƯA qua xác nhận vào ngăn `unverified_hypotheses`."""
    ensure_memory_structure(memory)
    uh = memory["unverified_hypotheses"]
    uh[:] = [x for x in uh if not (isinstance(x, dict) and x.get("key") == key)]
    uh.append({
        "key": key,
        "value": value,
        "status": "unverified",
        "evidence": {"channel": channel, "exact_text": exact_text or value, "step": step},
    })


def _put_verified(
    memory: dict[str, Any],
    key: str,
    value: str,
    *,
    durability: str,
    channel: str,
    step: int,
    exact_text: str = "",
    status: str = "verified_active",
) -> None:
    """Ghi một dữ kiện ĐÃ XÁC THỰC vào ngăn `verified_facts` (`durability`: `"durable"` | `"ephemeral"`)."""
    ensure_memory_structure(memory)
    ev: dict[str, Any] = {"channel": channel, "step": step}
    if exact_text:
        ev["exact_text"] = exact_text
    memory["verified_facts"][key] = {
        "key": key,
        "value": value,
        "durability": durability,
        "status": status,
        "evidence": ev,
    }


def update_memory(
    snapshot: Snapshot,
    memory: dict[str, Any],
    ctx: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Chưng cất dữ kiện từ `snapshot` vào Bộ nhớ 3 ngăn (`verified_facts`, `unverified_hypotheses`, `tried_actions_log`).

    Kiểm nhanh riêng tệp này (Quick Unit Test):
      python -m pytest -q tests/public -k Memory   # $0, thuần Python < 0.1s không cần mở trình duyệt

    Bản nền đang chạy (Naive Baseline):
      Khởi tạo sạch 3 ngăn bằng `ensure_memory_structure(memory)` để tuyệt đối không lỗi `KeyError`
      và trả lại `memory`, NHƯNG chưa trích xuất tài khoản/mức cọc từ Khay ví, chưa kiểm bằng chứng
      mở khóa đồng trước khi thăng cấp mã tem `LC-xx`, và chưa hạ trạng thái biểu mẫu (`needs_reverify`)
      khi `page_events` báo `alert_appeared` hoặc `form_rebuilt`.

    Tiêu chí kiểm chứng (Verification Criteria):
      - Hàm thuần Python (không nhận `page`, không import `perception.py`), trả về `dict` bộ nhớ đã cập nhật.
      - Nhóm A (Nâng cấp có bằng chứng): mã tem `LC-xx` nhìn thấy khi ổ khóa đồng ĐANG KHÓA chỉ nằm trong
        `unverified_hypotheses`; chỉ thăng cấp lên `verified_facts` (`durability="durable"`) sau khi có bằng chứng mở khóa.
      - Nhóm D (Hạn dùng theo sự kiện): khi có `alert_appeared` / `form_rebuilt`, hạ trạng thái biểu mẫu
        (`ephemeral`) sang `status="needs_reverify"` nhưng GIỮ NGUYÊN mọi sự thật bền (`durable`) xuyên phòng.

    [Lựa chọn kiến trúc · Architecture Choice]:
      Bạn hoàn toàn tự do đặt tên khóa bên trong `verified_facts` và thiết kế cơ chế phát hiện form đã
      điền lại đủ trường (dựa trên `tried_actions_log`, `statuses`, hay tổ hợp điều khiển). Máy chấm kiểm
      theo hành vi thực tế qua cặp phép thử đối ngẫu A–D chứ không khóa tên khóa nội bộ.
    """
    ensure_memory_structure(memory)
    text = str(snapshot.get("text") or "")
    text_low = text.casefold()
    refs = snapshot.get("refs") or []
    alerts = [str(a) for a in (snapshot.get("alerts") or []) if str(a).strip()]
    statuses = [str(s) for s in (snapshot.get("statuses") or []) if str(s).strip()]
    statuses_low = " ".join(statuses).casefold()
    step = int((ctx or {}).get("step_index") or 0)
    events = _read_page_events(memory, ctx)

    # 1. Trích xuất dữ kiện bền từ Khay ví thành viên (tài khoản nhận cọc & mức cọc)
    if "khay ví" in text_low or "tài khoản nhận cọc" in text_low:
        m_acc = re.search(r"\b(TK-[A-Z0-9-]+?)(?=Copy\b|[^A-Z0-9-]|$)", text)
        if m_acc:
            acc = m_acc.group(1)
            _put_verified(
                memory,
                "wallet_receiver",
                acc,
                durability="durable",
                channel="dom_text",
                step=step,
                exact_text=acc,
            )
            memory["wallet_receiver"] = acc

        m_amt = re.search(
            r"(?:Mức cọc(?:\s+quy định)?|Tiền cọc|Số tiền cọc)\s*[:\-]?\s*([\d.,]+)\s*(?:đ|vnd)?",
            text,
            re.IGNORECASE,
        )
        if m_amt:
            amt_digits = re.sub(r"\D", "", m_amt.group(1))
            if amt_digits:
                _put_verified(
                    memory,
                    "deposit_amount",
                    amt_digits,
                    durability="durable",
                    channel="dom_text",
                    step=step,
                    exact_text=m_amt.group(0),
                )
                memory["deposit_amount"] = amt_digits

    # 2. Nhóm A: Mã tem LC-xx chỉ thăng cấp lên verified_facts (durable) khi có bằng chứng mở khóa đồng
    lock_opened = (
        ("đã mở khóa" in text_low or "ấn bản đang cầm" in text_low or "đã mở" in statuses_low)
        and "đang khóa" not in text_low
        and "chưa mở" not in text_low
    )
    m_held = re.search(r"(?:Ấn bản đang cầm|xác nhận ấn bản)[^:\n]*[:\-—]?\s*(LC-\d+)\b", text, re.IGNORECASE)
    stamps_in_text = re.findall(r"\bLC-\d+\b", text)
    stamp_candidate = m_held.group(1) if m_held else (stamps_in_text[-1] if stamps_in_text else "")

    if not stamp_candidate and lock_opened:
        m_st_status = re.search(r"\b(LC-\d+)\b", " ".join(statuses))
        if m_st_status:
            stamp_candidate = m_st_status.group(1)

    # Nếu vừa qua phòng sau khi bấm "Mở chốt khóa đồng" thành công, thăng cấp candidate_stamp từ unverified_hypotheses
    if not stamp_candidate and events.get("room_changed"):
        tried = memory.get("tried_actions_log") or []
        last_act = tried[-1] if tried and isinstance(tried[-1], Mapping) else None
        if last_act and last_act.get("ok") is True and "khóa" in str(last_act.get("name") or "").casefold():
            for uh in memory.get("unverified_hypotheses") or []:
                if isinstance(uh, Mapping) and uh.get("key") == "candidate_stamp" and uh.get("value"):
                    cand = str(uh["value"])
                    _put_verified(
                        memory,
                        "selected_stamp",
                        cand,
                        durability="durable",
                        channel="action_result",
                        step=step,
                        exact_text=cand,
                    )
                    memory["selected_stamp"] = cand
                    memory["unverified_hypotheses"] = [
                        x for x in memory["unverified_hypotheses"]
                        if not (isinstance(x, dict) and x.get("key") == "candidate_stamp" and x.get("value") == cand)
                    ]
                    break

    if stamp_candidate:
        if lock_opened:
            ch = "dom_text" if stamp_candidate in text else "action_result"
            _put_verified(
                memory,
                "selected_stamp",
                stamp_candidate,
                durability="durable",
                channel=ch,
                step=step,
                exact_text=stamp_candidate if ch == "dom_text" else "",
            )
            memory["selected_stamp"] = stamp_candidate
            memory["unverified_hypotheses"] = [
                x for x in memory["unverified_hypotheses"]
                if not (isinstance(x, dict) and x.get("key") == "candidate_stamp" and x.get("value") == stamp_candidate)
            ]
        else:
            _put_unverified(
                memory,
                "candidate_stamp",
                stamp_candidate,
                step=step,
                exact_text=stamp_candidate,
                channel="dom_text",
            )

    # 3. Nhóm D: Hạ trạng thái biểu mẫu (ephemeral) khi form vừa dựng lại hoặc có alert mới, giữ nguyên durable
    has_invalid = any(isinstance(r, Mapping) and bool(r.get("aria_invalid")) for r in refs)
    alerts_low = " ".join(alerts).casefold()
    is_form_alert = any(
        k in alerts_low for k in ("thiếu trường", "bắt buộc", "không hợp lệ", "điền lại", "dựng lại", "xóa trắng", "nguồn ví", "cam kết")
    )
    new_form_incident = bool(
        events.get("form_rebuilt")
        or (events.get("alert_appeared") and (is_form_alert or has_invalid))
        or (not memory.get("_form_dirty") and (has_invalid or is_form_alert))
    )
    if new_form_incident:
        memory["_form_dirty"] = True
        memory["_form_dirty_step"] = step
        vf = memory.get("verified_facts")
        if isinstance(vf, dict):
            for entry in vf.values():
                if isinstance(entry, dict) and entry.get("durability") == "ephemeral":
                    entry["status"] = "needs_reverify"
            _put_verified(
                memory,
                "form_submission_state",
                "form_needs_reverify",
                durability="ephemeral",
                channel="dom_event",
                step=step,
                status="needs_reverify",
            )
    elif "đã điền lại" in statuses_low:
        memory["_form_dirty"] = False
        vf = memory.get("verified_facts")
        if isinstance(vf, dict) and isinstance(vf.get("form_submission_state"), dict):
            vf["form_submission_state"]["status"] = "verified_active"
            vf["form_submission_state"]["value"] = "form_ready"
    elif events.get("room_changed"):
        memory["_form_dirty"] = False
        vf = memory.get("verified_facts")
        if isinstance(vf, dict) and isinstance(vf.get("form_submission_state"), dict):
            vf["form_submission_state"]["status"] = "verified_active"
            vf["form_submission_state"]["value"] = "form_ready"
    elif memory.get("_form_dirty"):
        dirty_step = int(memory.get("_form_dirty_step") or 0)
        tried = memory.get("tried_actions_log") or []
        refilled_count = sum(
            1 for t in tried
            if isinstance(t, Mapping)
            and int(t.get("step") or 0) >= dirty_step
            and t.get("ok") is True
            and t.get("action_type") in ("fill_ref", "select_ref", "check_ref")
        )
        form_controls_count = sum(
            1 for r in refs
            if isinstance(r, Mapping) and r.get("role") in ("textbox", "combobox", "checkbox")
        )
        if form_controls_count > 0 and refilled_count >= form_controls_count:
            memory["_form_dirty"] = False
            vf = memory.get("verified_facts")
            if isinstance(vf, dict) and isinstance(vf.get("form_submission_state"), dict):
                vf["form_submission_state"]["status"] = "verified_active"
                vf["form_submission_state"]["value"] = "form_ready"

    return memory
