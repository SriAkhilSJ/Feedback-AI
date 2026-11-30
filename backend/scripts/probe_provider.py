"""Prove the configured analysis provider answers, without printing the key.

Runs masking, then one real call, and prints only the provider name, the model,
and the sentiment/category it returned. Never prints a URL parameter or key.
"""

from app.config import settings
from app.services.analysis import build_provider
from app.services.masking import mask


SAMPLE = (
    "Checkout took three tries and support never answered. "
    "Reach me on jane.doe@example.com or 07700 900123."
)


def main() -> None:
    try:
        provider = build_provider(settings)
    except Exception as exc:  # noqa: BLE001 - the message is the finding
        print("provider not built:", exc)
        return

    print("provider:", settings.LLM_PROVIDER)
    print("model:", getattr(provider, "model", "?"))

    masked = mask(SAMPLE, None)
    leaked = "jane.doe@example.com" in masked or "07700 900123" in masked
    print("masked sample carries the email or phone:", leaked)

    try:
        result = provider.classify(masked)
    except Exception as exc:  # noqa: BLE001 - the message is the finding
        print("call failed:", type(exc).__name__, str(exc)[:200])
        return

    print("sentiment:", result.get("sentiment"))
    print("score:", result.get("score"))
    print("category:", result.get("category"))
    print("key_phrase:", result.get("key_phrase"))


if __name__ == "__main__":
    main()
