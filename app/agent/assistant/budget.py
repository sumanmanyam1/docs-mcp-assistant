"""Per-request hook: enforces the call caps, truncates tool results, records what was read."""

import json
import time
from typing import Any

from strands.hooks import (
    AfterToolCallEvent,
    BeforeModelCallEvent,
    BeforeToolCallEvent,
    HookProvider,
    HookRegistry,
)

from . import limits


class RequestBudget(HookProvider):
    """One instance per request. Not shared between requests."""

    def __init__(self, *, max_model_calls: int = limits.MAX_MODEL_CALLS,
                 max_tool_calls: int = limits.MAX_TOOL_CALLS,
                 deadline_s: float = limits.REQUEST_TIMEOUT_S):
        self.max_model_calls = max_model_calls
        self.max_tool_calls = max_tool_calls
        self.deadline = time.monotonic() + deadline_s
        self.model_calls = 0
        self.tool_calls = 0
        self.limits_hit: set[str] = set()
        self.read_chunk_ids: set[str] = set()

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BeforeModelCallEvent, self._before_model)
        registry.add_callback(BeforeToolCallEvent, self._before_tool)
        registry.add_callback(AfterToolCallEvent, self._after_tool)

    def _past_deadline(self) -> bool:
        if time.monotonic() > self.deadline:
            self.limits_hit.add("timeout")
            return True
        return False

    def _before_model(self, event: BeforeModelCallEvent) -> None:
        if self.model_calls >= self.max_model_calls:
            self.limits_hit.add("model_calls")
            event.cancel = "Model call limit reached."
        elif self._past_deadline():
            event.cancel = "Time limit reached."
        else:
            self.model_calls += 1

    def _before_tool(self, event: BeforeToolCallEvent) -> None:
        if self.tool_calls >= self.max_tool_calls:
            self.limits_hit.add("tool_calls")
            event.cancel_tool = "Tool call limit reached."
        elif self._past_deadline():
            event.cancel_tool = "Time limit reached."
        else:
            self.tool_calls += 1

    def _after_tool(self, event: AfterToolCallEvent) -> None:
        result = event.result
        if not result or result.get("status") == "error":
            return
        name = event.tool_use.get("name", "")
        content = []
        for block in result.get("content", []):
            if "text" in block:
                text = block["text"]
                if name.endswith("read_doc"):
                    self._record_read(text)
                if len(text) > limits.MAX_TOOL_RESULT_CHARS:
                    block = {"text": text[: limits.MAX_TOOL_RESULT_CHARS] + " [truncated]"}
            content.append(block)
        event.result = {**result, "content": content}

    def _record_read(self, text: str) -> None:
        try:
            data = json.loads(text)
        except ValueError:
            return
        if isinstance(data, dict) and "error" not in data and isinstance(data.get("chunk_id"), str):
            self.read_chunk_ids.add(data["chunk_id"])
