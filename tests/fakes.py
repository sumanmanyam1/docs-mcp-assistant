"""Scripted Strands model so assistant tests are deterministic and need no AWS credentials."""

import asyncio
import json
from collections.abc import AsyncIterable, Callable
from typing import Any

from strands.models import Model

Step = tuple  # ("text", str) | ("tools", [(name, input), ...]) | ("sleep", seconds)


class ScriptedModel(Model):
    """Plays back steps, one per model call. The last step repeats if the script runs out."""

    def __init__(self, steps: list[Step] | Callable[[int], Step]):
        self._steps = steps
        self.calls = 0

    def update_config(self, **model_config: Any) -> None:
        pass

    def get_config(self) -> Any:
        return {}

    async def structured_output(self, output_model, prompt, system_prompt=None, **kwargs):  # pragma: no cover
        raise NotImplementedError
        yield

    def _next(self) -> Step:
        index = self.calls
        self.calls += 1
        if callable(self._steps):
            return self._steps(index)
        return self._steps[min(index, len(self._steps) - 1)]

    async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs) -> AsyncIterable[dict]:
        step = self._next()
        yield {"messageStart": {"role": "assistant"}}
        if step[0] == "sleep":
            await asyncio.sleep(step[1])
            step = ("text", "late")
        if step[0] == "text":
            yield {"contentBlockStart": {"start": {}}}
            yield {"contentBlockDelta": {"delta": {"text": step[1]}}}
            yield {"contentBlockStop": {}}
            stop = "end_turn"
        else:
            for i, (name, tool_input) in enumerate(step[1]):
                yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": f"t{self.calls}-{i}", "name": name}}}}
                yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(tool_input)}}}}
                yield {"contentBlockStop": {}}
            stop = "tool_use"
        yield {"messageStop": {"stopReason": stop}}
        yield {"metadata": {"usage": {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15},
                            "metrics": {"latencyMs": 1}}}
