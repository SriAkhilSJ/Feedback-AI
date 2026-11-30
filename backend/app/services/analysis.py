"""Analysis: the one place text leaves the system, and it leaves masked.

The provider is chosen by configuration (BR4.1). Both supported providers speak
the OpenAI chat-completions shape, so one client runs either. Timeouts are 30 s
to connect and 60 s to read, one retry with backoff follows a transient failure,
and a failure that survives the retry is surfaced as its own cause rather than
replaced with invented sentiment (BR4.4, RR-1).
"""

import json
import logging
import time
from typing import Any, Dict, Optional, Protocol
import httpx

from app.config import Settings, settings as default_settings
from app.core.failures import ProviderConfigError, ProviderError, ProviderPayloadError
from app.core.redaction import contains_identifier
from app.services.masking import mask_record

logger = logging.getLogger(__name__)

CATEGORIES = (
    "Product",
    "Pricing",
    "Support",
    "Delivery",
    "Billing",
    "Checkout",
    "Login",
    "Usability",
    "Other",
)

CATEGORY_LOOKUP = {category.lower(): category for category in CATEGORIES}

# Bumped whenever the prompt or the model's contract changes what an answer
# means. A stored result is only ever reused under the same version: a result
# produced by "the first key phrase in the feedback" is not the same measurement
# as one produced by a canonical topic label, and reusing it would pin a record
# to an answer the current rule does not accept.
#
# 1 — free-text key phrase (the original prompt)
# 2 — canonical two-to-four-word topic
ANALYSIS_VERSION = 2

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GEMINI_DEFAULT_MODEL = "gemini-2.0-flash"
OPENAI_BASE_URL = "https://api.openai.com/v1"
OPENAI_DEFAULT_MODEL = "gpt-4o-mini"

SYSTEM_PROMPT = (
    "You classify customer feedback. Answer with one JSON object and nothing else: "
    '{"score": <number from -1.0 to 1.0>, "category": <one of '
    + ", ".join(CATEGORIES)
    + '>, "key_phrase": <the topic of the feedback, two to four lowercase words>}. '
    "Negative scores mean the customer is unhappy. Use the category that names the "
    "subject of the feedback; use Other when none fits. The key_phrase is a topic "
    "label, not a quote: name what the feedback is about, drop the customer's own "
    "wording and any detail specific to one person, and write the same topic the "
    "same way every time (for example \"checkout crash\", \"slow support\", "
    "\"late delivery\", \"fast delivery\", \"high pricing\"). Two people describing "
    "the same problem must produce the same key_phrase."
)


class AnalysisProvider(Protocol):
    """What the run service may ask of a provider."""

    name: str

    def classify(self, text: str) -> Dict[str, Any]:
        """Classify one already-masked text."""
        ...


def sentiment_from_score(score: float, band: float = 0.05) -> str:
    """Map a score to its band: above +band positive, below −band negative (BR4.2)."""
    if score > band:
        return "positive"
    if score < -band:
        return "negative"
    return "neutral"


def normalise_category(raw: Any) -> Dict[str, Any]:
    """Return ``{"category": <in-set value>, "substituted": bool}`` (BR4.3).

    A value outside the fixed set is mapped to ``Other`` and the substitution is
    recorded, so no out-of-set value is ever stored.
    """
    candidate = str(raw or "").strip()
    if candidate.lower() in CATEGORY_LOOKUP:
        return {"category": CATEGORY_LOOKUP[candidate.lower()], "substituted": False}
    return {"category": "Other", "substituted": True}


def build_payload(record: Dict[str, Any]) -> Dict[str, str]:
    """Build the analysis payload for one record.

    Two fields are read: the text and the customer name (which is masked out of
    the text). Submitter identity fields are never read, and the function refuses
    rather than sending text that still carries an identifier (BR3.6).

    BR3.7 is held by construction: the payload is this whitelist of one key, so
    no identity field can enter it. A guard that looped over the identity field
    names and asked whether any was a payload key could never fire and has been
    removed rather than left looking like enforcement.
    """
    text = mask_record(record)
    payload = {"text": text}

    if contains_identifier(text):
        raise ProviderPayloadError(
            "The masked text still carries an identifier, so it was not sent."
        )
    return payload


class OpenAICompatibleProvider:
    """An OpenAI-shaped chat-completions client with one retry."""

    name = "openai-compatible"

    def __init__(
        self,
        provider_name: str,
        base_url: str,
        model: str,
        api_key: str,
        connect_timeout: float = 30.0,
        read_timeout: float = 60.0,
        backoff_seconds: float = 2.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.name = provider_name
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.backoff_seconds = backoff_seconds
        self._client = httpx.Client(
            timeout=httpx.Timeout(
                connect=connect_timeout,
                read=read_timeout,
                write=connect_timeout,
                pool=connect_timeout,
            ),
            transport=transport,
        )

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def _request(self, text: str) -> str:
        body = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        }
        response = self._client.post(
            f"{self.base_url}/chat/completions",
            json=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        if response.status_code == 429 or response.status_code >= 500:
            raise ProviderError(
                f"The analysis service answered {response.status_code}.", retryable=True
            )
        if response.status_code >= 400:
            # A 400/401/403 is a configuration problem; retrying cannot fix it.
            raise ProviderError(
                f"The analysis service refused the request ({response.status_code}).",
                retryable=False,
            )
        payload = response.json()
        try:
            return str(payload["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("The analysis service returned an unexpected shape.", retryable=True) from exc

    def classify(self, text: str) -> Dict[str, Any]:
        """Classify one text, retrying once on a transient failure."""
        attempts = 2
        last_error: Optional[ProviderError] = None
        for attempt in range(attempts):
            try:
                content = self._request(text)
                return _parse_answer(content)
            except ProviderError as exc:
                last_error = exc
                if not exc.retryable or attempt == attempts - 1:
                    break
                logger.warning("Analysis call failed (%s); retrying once.", exc)
                time.sleep(self.backoff_seconds)
            except httpx.TimeoutException as exc:
                last_error = ProviderError("The analysis service timed out.", retryable=True)
                if attempt == attempts - 1:
                    break
                logger.warning("Analysis call timed out; retrying once.")
                time.sleep(self.backoff_seconds)
            except httpx.HTTPError as exc:
                last_error = ProviderError(
                    f"The analysis service could not be reached ({type(exc).__name__}).",
                    retryable=True,
                )
                if attempt == attempts - 1:
                    break
                logger.warning("Analysis call could not connect; retrying once.")
                time.sleep(self.backoff_seconds)

        assert last_error is not None
        raise last_error


def _parse_answer(content: str) -> Dict[str, Any]:
    """Parse the model's JSON answer, tolerating a fenced code block."""
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ProviderError("The analysis service returned unreadable JSON.", retryable=True) from exc

    try:
        score = float(parsed["score"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ProviderError("The analysis answer carried no usable score.", retryable=True) from exc
    category = parsed.get("category", "")
    key_phrase = parsed.get("key_phrase", "")
    if not isinstance(category, str) or not isinstance(key_phrase, str):
        raise ProviderError("The analysis answer carried no usable category.", retryable=True)

    return {
        "score": max(-1.0, min(1.0, score)),
        "category": category,
        "key_phrase": " ".join(key_phrase.split())[:120],
    }


def build_provider(config: Settings | None = None) -> AnalysisProvider:
    """Build the provider the environment names, or refuse naming the setting."""
    active = config or default_settings
    choice = (active.LLM_PROVIDER or "").strip().lower()

    if choice == "gemini":
        key = active.GEMINI_API_KEY
        base_url = active.LLM_BASE_URL or GEMINI_BASE_URL
        model = active.LLM_MODEL or GEMINI_DEFAULT_MODEL
        key_setting = "GEMINI_API_KEY"
    elif choice == "openai":
        key = active.OPENAI_API_KEY
        base_url = active.LLM_BASE_URL or OPENAI_BASE_URL
        model = active.LLM_MODEL or OPENAI_DEFAULT_MODEL
        key_setting = "OPENAI_API_KEY"
    elif active.LLM_BASE_URL and active.LLM_API_KEY:
        # Any other name is a custom OpenAI-compatible endpoint (BR4.1): the
        # provider is configuration, so a new one needs no code change.
        key = active.LLM_API_KEY
        base_url = active.LLM_BASE_URL
        model = active.LLM_MODEL or OPENAI_DEFAULT_MODEL
        key_setting = "LLM_API_KEY"
    else:
        raise ProviderConfigError(
            f"LLM_PROVIDER is {active.LLM_PROVIDER!r}; this build supports 'gemini', 'openai', "
            "or any OpenAI-compatible endpoint named by LLM_BASE_URL plus LLM_API_KEY.",
            setting="LLM_PROVIDER",
        )

    if not key:
        raise ProviderConfigError(
            f"LLM_PROVIDER names {choice} but {key_setting} is empty. Set {key_setting} in the environment.",
            setting=key_setting,
        )

    return OpenAICompatibleProvider(
        provider_name=choice,
        base_url=base_url,
        model=model,
        api_key=key,
        connect_timeout=active.LLM_CONNECT_TIMEOUT_SECONDS,
        read_timeout=active.LLM_READ_TIMEOUT_SECONDS,
        backoff_seconds=active.LLM_RETRY_BACKOFF_SECONDS,
    )


def get_provider_factory() -> Any:
    """FastAPI dependency returning a zero-argument provider factory.

    Tests override this with a stub so no test reaches the real model.
    """
    return lambda: build_provider(default_settings)


def analyse_record(
    record: Dict[str, Any],
    provider: AnalysisProvider,
    band: float = 0.05,
) -> Dict[str, Any]:
    """Analyse one record and return the fields written to ``analysis_results``."""
    payload = build_payload(record)
    answer = provider.classify(payload["text"])
    score = max(-1.0, min(1.0, float(answer.get("score", 0.0))))
    category = normalise_category(answer.get("category"))
    key_phrase = str(answer.get("key_phrase") or "").strip()

    return {
        "feedback_id": record["id"],
        "sentiment": sentiment_from_score(score, band),
        "sentiment_score": score,
        "category": category["category"],
        "category_substituted": category["substituted"],
        "key_phrase": key_phrase,
        "provider": provider.name,
    }
