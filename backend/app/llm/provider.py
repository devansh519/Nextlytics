import os
import time

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APITimeoutError,
    Groq,
    RateLimitError,
)

load_dotenv()


class LLMProvider:

    def __init__(self):

        self.model = os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-20b",
        )

        self.max_retries = int(
            os.getenv(
                "LLM_MAX_RETRIES",
                "2",
            )
        )

        self.retry_delay = float(
            os.getenv(
                "LLM_RETRY_DELAY",
                "1",
            )
        )

        api_key = os.getenv(
            "GROQ_API_KEY"
        )

        self.client = None

        if api_key:
            self.client = Groq(
                api_key=api_key
            )

    def chat(
        self,
        messages: list[dict[str, str]],
        **kwargs,
    ):

        if self.client is None:
            raise RuntimeError(
                "GROQ_API_KEY is not configured."
            )

        attempt = 0

        while True:

            try:

                return self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    **kwargs,
                )

            except (
                RateLimitError,
                APITimeoutError,
                APIConnectionError,
            ):

                if attempt >= self.max_retries:
                    raise

                delay = (
                    self.retry_delay
                    * (2 ** attempt)
                )

                time.sleep(delay)

                attempt += 1


llm_provider = LLMProvider()                          