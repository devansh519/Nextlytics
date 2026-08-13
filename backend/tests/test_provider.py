from types import SimpleNamespace

import pytest

from backend.app.llm.provider import LLMProvider


def mock_completion():
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="test response"
                )
            )
        ]
    )


def mock_rate_limit_error():
    from groq import RateLimitError

    request = SimpleNamespace()

    response = SimpleNamespace(
        status_code=429,
        headers={},
        request=request,
    )

    return RateLimitError(
        "rate limited",
        response=response,
        body={
            "error": {
                "message": "rate limited",
            }
        },
    )


def test_provider_chat_success(monkeypatch):

    provider = LLMProvider()

    provider.client = SimpleNamespace()

    calls = []

    def mock_create(**kwargs):
        calls.append(kwargs)
        return mock_completion()

    provider.client.chat = SimpleNamespace(
        completions=SimpleNamespace(
            create=mock_create
        )
    )

    result = provider.chat(
        messages=[
            {
                "role": "user",
                "content": "hello",
            }
        ]
    )

    assert result.choices[0].message.content == (
        "test response"
    )

    assert len(calls) == 1


def test_provider_retries_rate_limit(
    monkeypatch,
):

    provider = LLMProvider()

    provider.client = SimpleNamespace()

    provider.max_retries = 2
    provider.retry_delay = 0

    calls = []

    error = mock_rate_limit_error()

    def mock_create(**kwargs):

        calls.append(kwargs)

        if len(calls) < 3:
            raise error

        return mock_completion()

    provider.client.chat = SimpleNamespace(
        completions=SimpleNamespace(
            create=mock_create
        )
    )

    monkeypatch.setattr(
        "backend.app.llm.provider.time.sleep",
        lambda _: None,
    )

    result = provider.chat(
        messages=[
            {
                "role": "user",
                "content": "hello",
            }
        ]
    )

    assert result.choices[0].message.content == (
        "test response"
    )

    assert len(calls) == 3


def test_provider_stops_after_max_retries(
    monkeypatch,
):

    provider = LLMProvider()

    provider.client = SimpleNamespace()

    provider.max_retries = 2
    provider.retry_delay = 0

    calls = []

    error = mock_rate_limit_error()

    def mock_create(**kwargs):

        calls.append(kwargs)
        raise error

    provider.client.chat = SimpleNamespace(
        completions=SimpleNamespace(
            create=mock_create
        )
    )

    monkeypatch.setattr(
        "backend.app.llm.provider.time.sleep",
        lambda _: None,
    )

    with pytest.raises(Exception) as exc_info:

        provider.chat(
            messages=[
                {
                    "role": "user",
                    "content": "hello",
                }
            ]
        )

    assert exc_info.type.__name__ == "RateLimitError"
    assert len(calls) == 3


def test_provider_retries_timeout(
    monkeypatch,
):

    provider = LLMProvider()

    provider.client = SimpleNamespace()

    provider.max_retries = 1
    provider.retry_delay = 0

    calls = []

    from groq import APITimeoutError

    error = APITimeoutError(
        request=None
    )

    def mock_create(**kwargs):

        calls.append(kwargs)

        if len(calls) == 1:
            raise error

        return mock_completion()

    provider.client.chat = SimpleNamespace(
        completions=SimpleNamespace(
            create=mock_create
        )
    )

    monkeypatch.setattr(
        "backend.app.llm.provider.time.sleep",
        lambda _: None,
    )

    result = provider.chat(
        messages=[
            {
                "role": "user",
                "content": "hello",
            }
        ]
    )

    assert result.choices[0].message.content == (
        "test response"
    )

    assert len(calls) == 2


def test_provider_does_not_retry_without_api_key():

    provider = LLMProvider()

    provider.client = None

    with pytest.raises(RuntimeError):

        provider.chat(
            messages=[
                {
                    "role": "user",
                    "content": "hello",
                }
            ]
        )