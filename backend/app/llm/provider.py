from groq import Groq

from ..core.config import settings


class LLMProvider:

    def __init__(self) -> None:

        if settings.llm_provider != "groq":
            raise ValueError(
                f"Unsupported LLM provider: "
                f"{settings.llm_provider}"
            )

        self.client = Groq(
            api_key=settings.groq_api_key
        )

        self.model = settings.llm_model

    def chat(
        self,
        messages: list[dict],
        **kwargs,
    ):
        return self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            **kwargs,
        )


llm_provider = LLMProvider()