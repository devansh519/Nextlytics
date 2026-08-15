import os
import time

from groq import (
    APITimeoutError,
    Groq,
    RateLimitError,
)

from ..core.config import settings
from ...observability.trace import RuntimeTrace


class LLMProvider:

    def __init__(self):

        # Use centralized Pydantic Settings so .env is loaded
        # consistently for the application and CLI.
        self.api_key = settings.groq_api_key

        self.model = os.getenv(
            "GROQ_MODEL",
            settings.llm_model,
        )

        self.max_retries = int(
            os.getenv(
                "GROQ_MAX_RETRIES",
                "2",
            )
        )

        self.retry_delay = float(
            os.getenv(
                "GROQ_RETRY_DELAY",
                "1",
            )
        )

        self.client = None

        if self.api_key:
            self.client = Groq(
                api_key=self.api_key
            )

    def chat(
        self,
        messages: list[dict[str, str]],
        runtime_trace: RuntimeTrace | None = None,
        **kwargs,
    ):

        if self.client is None:
            if runtime_trace:
                runtime_trace.record_error(
                    error_type="ConfigurationError",
                    message=(
                        "GROQ_API_KEY is not configured."
                    ),
                )

            raise RuntimeError(
                "GROQ_API_KEY is not configured."
            )

        last_error = None

        for attempt in range(
            self.max_retries + 1
        ):

            if runtime_trace:
                runtime_trace.start_llm_call()

            try:

                response = (
                    self.client
                    .chat
                    .completions
                    .create(
                        model=self.model,
                        messages=messages,
                        **kwargs,
                    )
                )

                usage = getattr(
                    response,
                    "usage",
                    None,
                )

                input_tokens = int(
                    getattr(
                        usage,
                        "prompt_tokens",
                        0,
                    )
                    or 0
                )

                output_tokens = int(
                    getattr(
                        usage,
                        "completion_tokens",
                        0,
                    )
                    or 0
                )

                if runtime_trace:
                    runtime_trace.finish_llm_call(
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                    )

                return response

            except RateLimitError as error:

                last_error = error

                if runtime_trace:
                    runtime_trace.record_error(
                        error_type="RateLimitError",
                        message=str(error),
                    )

                if attempt >= self.max_retries:
                    break

                if runtime_trace:
                    runtime_trace.record_retry(
                        reason="rate_limit",
                    )

                time.sleep(
                    self.retry_delay
                )

            except (
                APITimeoutError,
                TimeoutError,
                ConnectionError,
            ) as error:

                last_error = error

                if runtime_trace:
                    runtime_trace.record_error(
                        error_type=type(
                            error
                        ).__name__,
                        message=str(error),
                    )

                if attempt >= self.max_retries:
                    break

                if runtime_trace:
                    runtime_trace.record_retry(
                        reason=type(
                            error
                        ).__name__,
                    )

                time.sleep(
                    self.retry_delay
                )

            except Exception as error:

                if runtime_trace:
                    runtime_trace.record_error(
                        error_type=type(
                            error
                        ).__name__,
                        message=str(error),
                    )

                raise

        raise last_error


llm_provider = LLMProvider()