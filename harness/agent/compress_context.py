"""Mô-đun [5] — Nén & tổ chức ngữ cảnh gửi cho LLM ở mỗi bước (`harness/agent/compress_context.py`)."""
from __future__ import annotations

import re
from typing import Any, Mapping

from harness.runtime.types import Snapshot, StepContext

_MULTI_BLANK_RE = re.compile(r"\n{3,}")
_MAX_PROMPT_CHARS = 60_000


def compress_context(
    snapshot: Snapshot,
    route: Mapping[str, Any],
    ctx: StepContext,
    default_prompt: str,
) -> str:
    """Tinh gọn `default_prompt` trước khi `harness/runtime/runner.py` gắn vào `ctx["compressed_prompt"]` cho `run_agent_step`."""
    _ = (snapshot, route, ctx)
    raw = str(default_prompt or "")
    if not raw.strip():
        return default_prompt

    # Gộp dòng trống thừa và khoảng trắng cuối dòng, giữ nguyên 100% các thẻ bằng chứng & refs
    lines = [ln.rstrip() for ln in raw.splitlines()]
    cleaned = _MULTI_BLANK_RE.sub("\n\n", "\n".join(lines)).strip()
    if not cleaned:
        return raw[:_MAX_PROMPT_CHARS]
    return cleaned[:_MAX_PROMPT_CHARS]
