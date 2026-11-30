"""Domain failures that are not HTTP responses.

A service raises one of these; a route decides which status it becomes. Keeping
them here stops a provider detail from leaking into the HTTP layer, and stops
the HTTP layer from importing an HTTP client.
"""


class ProviderError(Exception):
    """The model provider could not answer.

    ``retryable`` says whether the same request could plausibly succeed: a 429,
    a 5xx, a timeout and unreadable JSON are retryable; a 401 or a malformed
    request is not.
    """

    def __init__(self, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class ProviderPayloadError(Exception):
    """The payload was not safe to send, so it was not sent (BR3.6, BR3.7)."""


class ProviderConfigError(Exception):
    """The configured provider cannot be used; the message names the setting."""

    def __init__(self, message: str, setting: str) -> None:
        super().__init__(message)
        self.setting = setting
