"""Analysis: bands, the category set, provider selection and the retry (BR4)."""

import json

import httpx
import pytest

from app.config import Settings
from app.core.failures import ProviderConfigError, ProviderError
from app.services.analysis import (
    CATEGORIES,
    GEMINI_BASE_URL,
    OPENAI_BASE_URL,
    OpenAICompatibleProvider,
    build_provider,
    normalise_category,
    sentiment_from_score,
)


def test_sentiment_band_boundaries_are_inclusive():
    assert sentiment_from_score(0.06) == "positive"
    assert sentiment_from_score(0.05) == "neutral"
    assert sentiment_from_score(0.0) == "neutral"
    assert sentiment_from_score(-0.05) == "neutral"
    assert sentiment_from_score(-0.06) == "negative"


def test_category_set_is_the_fixed_nine():
    assert set(CATEGORIES) == {
        "Product",
        "Pricing",
        "Support",
        "Delivery",
        "Billing",
        "Checkout",
        "Login",
        "Usability",
        "Other",
    }


def test_category_is_accepted_case_insensitively():
    assert normalise_category("pricing") == {"category": "Pricing", "substituted": False}


def test_out_of_set_category_becomes_other_and_records_the_substitution():
    assert normalise_category("Shipping complaints") == {"category": "Other", "substituted": True}
    assert normalise_category(None) == {"category": "Other", "substituted": True}


def _settings(**overrides) -> Settings:
    """Settings for provider selection, with the machine's `.env` endpoint cleared.

    `load_dotenv()` runs at config import, so a real `LLM_BASE_URL`/`LLM_API_KEY`
    from `.env` would otherwise turn every provider name into the custom
    OpenAI-compatible branch — the stock providers would silently point at
    whatever endpoint the developer configured, and an unknown name would stop
    being unknown. A test of provider selection must not depend on that file.
    """
    base = {"LLM_BASE_URL": "", "LLM_API_KEY": "", "LLM_MODEL": ""}
    base.update(overrides)
    return Settings(**base)


def test_an_unknown_provider_names_the_setting():
    with pytest.raises(ProviderConfigError) as failure:
        build_provider(_settings(LLM_PROVIDER="mystery"))

    assert failure.value.setting == "LLM_PROVIDER"


def test_a_missing_key_names_the_key_setting():
    with pytest.raises(ProviderConfigError) as failure:
        build_provider(_settings(LLM_PROVIDER="gemini", GEMINI_API_KEY=""))

    assert failure.value.setting == "GEMINI_API_KEY"
    assert "GEMINI_API_KEY" in str(failure.value)


def test_gemini_and_openai_are_two_configurations_of_one_client():
    gemini = build_provider(_settings(LLM_PROVIDER="gemini", GEMINI_API_KEY="key"))
    openai = build_provider(_settings(LLM_PROVIDER="openai", OPENAI_API_KEY="key"))

    assert isinstance(gemini, OpenAICompatibleProvider)
    assert gemini.base_url == GEMINI_BASE_URL
    assert isinstance(openai, OpenAICompatibleProvider)
    assert openai.base_url == OPENAI_BASE_URL
    gemini.close()
    openai.close()


def test_any_openai_compatible_endpoint_is_a_configuration_not_a_code_change():
    """BR4.1: naming a new endpoint in configuration is enough."""
    provider = build_provider(
        _settings(
            LLM_PROVIDER="velona",
            LLM_BASE_URL="https://models.test/v1",
            LLM_API_KEY="key",
            LLM_MODEL="a-model",
        )
    )

    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.base_url == "https://models.test/v1"
    assert provider.model == "a-model"
    provider.close()



def _answer(score: float = 0.5, category: str = "Support", key_phrase: str = "slow support") -> dict:
    body = {"choices": [{"message": {"content": json.dumps(
        {"score": score, "category": category, "key_phrase": key_phrase}
    )}}]}
    return body


def _provider(handler, **kwargs) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(
        provider_name="openai",
        base_url="https://model.test/v1",
        model="test-model",
        api_key="secret",
        connect_timeout=1,
        read_timeout=1,
        backoff_seconds=0,
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


def test_a_transient_failure_is_retried_once_and_succeeds():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(500, json={"error": "boom"})
        return httpx.Response(200, json=_answer())

    provider = _provider(handler)
    try:
        result = provider.classify("masked text")
    finally:
        provider.close()

    assert len(calls) == 2
    assert result["score"] == 0.5


def test_a_permanent_failure_is_not_retried():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(401, json={"error": "bad key"})

    provider = _provider(handler)
    try:
        with pytest.raises(ProviderError):
            provider.classify("masked text")
    finally:
        provider.close()

    assert len(calls) == 1


def test_two_transient_failures_surface_as_a_provider_error():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(503, json={"error": "down"})

    provider = _provider(handler)
    try:
        with pytest.raises(ProviderError):
            provider.classify("masked text")
    finally:
        provider.close()

    assert len(calls) == 2


def test_a_fenced_json_answer_is_still_parsed():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '```json\n{"score": 0.9, "category": "Product", "key_phrase": "fast app"}\n```'}}]},
        )

    provider = _provider(handler)
    try:
        result = provider.classify("masked text")
    finally:
        provider.close()

    assert result["category"] == "Product"
    assert result["key_phrase"] == "fast app"


def test_unreadable_json_is_retried_then_refused():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]})

    provider = _provider(handler)
    try:
        with pytest.raises(ProviderError):
            provider.classify("masked text")
    finally:
        provider.close()

    assert len(calls) == 2


def test_a_timeout_is_retried_then_refused():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ReadTimeout("too slow", request=request)

    provider = _provider(handler)
    try:
        with pytest.raises(ProviderError):
            provider.classify("masked text")
    finally:
        provider.close()

    assert len(calls) == 2


def test_a_connection_failure_is_retried_then_refused():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ConnectError("no route", request=request)

    provider = _provider(handler)
    try:
        with pytest.raises(ProviderError):
            provider.classify("masked text")
    finally:
        provider.close()

    assert len(calls) == 2


def test_the_score_is_clamped_into_range():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_answer(score=4.2))

    provider = _provider(handler)
    try:
        result = provider.classify("masked text")
    finally:
        provider.close()

    assert result["score"] == 1.0


def test_a_response_without_choices_is_a_provider_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": []})

    provider = _provider(handler)
    try:
        with pytest.raises(ProviderError):
            provider.classify("masked text")
    finally:
        provider.close()


def test_an_answer_without_a_score_is_a_provider_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"category": "Product"}'}}]},
        )

    provider = _provider(handler)
    try:
        with pytest.raises(ProviderError):
            provider.classify("masked text")
    finally:
        provider.close()
