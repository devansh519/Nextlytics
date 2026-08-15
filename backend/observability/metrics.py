from dataclasses import dataclass, field
from time import perf_counter
from typing import Any


@dataclass
class RuntimeMetrics:
    start_time: float = field(
        default_factory=perf_counter
    )

    end_time: float | None = None

    llm_calls: int = 0
    tool_calls: int = 0
    retries: int = 0
    iterations: int = 0

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    errors: int = 0

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def latency_ms(self) -> float:
        end = (
            self.end_time
            if self.end_time is not None
            else perf_counter()
        )

        return (end - self.start_time) * 1000

    def finish(self) -> None:
        self.end_time = perf_counter()

    def record_llm_call(
        self,
        input_tokens: int = 0,
        output_tokens: int = 0,
    ) -> None:
        self.llm_calls += 1
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.total_tokens = (
            self.input_tokens
            + self.output_tokens
        )

    def record_tool_call(self) -> None:
        self.tool_calls += 1

    def record_retry(self) -> None:
        self.retries += 1

    def record_iteration(self) -> None:
        self.iterations += 1

    def record_error(self) -> None:
        self.errors += 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "latency_ms": round(
                self.latency_ms,
                2,
            ),
            "llm_calls": self.llm_calls,
            "tool_calls": self.tool_calls,
            "retries": self.retries,
            "iterations": self.iterations,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "errors": self.errors,
            "metadata": self.metadata,
        }