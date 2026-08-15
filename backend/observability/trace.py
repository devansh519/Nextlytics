from dataclasses import dataclass, field
from typing import Any

from .metrics import RuntimeMetrics


@dataclass
class RuntimeTrace:
    metrics: RuntimeMetrics = field(
        default_factory=RuntimeMetrics
    )

    events: list[dict[str, Any]] = field(
        default_factory=list
    )

    def add_event(
        self,
        event_type: str,
        **data: Any,
    ) -> None:
        self.events.append(
            {
                "type": event_type,
                **data,
            }
        )

    def start_llm_call(self) -> None:
        self.add_event("llm_call_start")

    def finish_llm_call(
        self,
        input_tokens: int = 0,
        output_tokens: int = 0,
    ) -> None:
        self.metrics.record_llm_call(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

        self.add_event(
            "llm_call_end",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

    def record_tool_call(
        self,
        tool_name: str,
        success: bool = True,
    ) -> None:
        self.metrics.record_tool_call()

        if not success:
            self.metrics.record_error()

        self.add_event(
            "tool_call",
            tool=tool_name,
            success=success,
        )

    def record_retry(
        self,
        reason: str | None = None,
    ) -> None:
        self.metrics.record_retry()

        self.add_event(
            "retry",
            reason=reason,
        )

    def record_iteration(self) -> None:
        self.metrics.record_iteration()
        self.add_event("iteration")

    def record_error(
        self,
        error_type: str,
        message: str,
    ) -> None:
        self.metrics.record_error()

        self.add_event(
            "error",
            error_type=error_type,
            message=message,
        )

    def finish(self) -> None:
        self.metrics.finish()

        self.add_event(
            "trace_complete",
            latency_ms=round(
                self.metrics.latency_ms,
                2,
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "metrics": self.metrics.to_dict(),
            "events": self.events,
        }