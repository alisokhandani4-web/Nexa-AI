
from abc import ABC, abstractmethod
from typing import Optional


# ==========================================
# PROVIDER EXCEPTIONS
# ==========================================

class ProviderError(Exception):
    """Base exception for AI provider errors."""


class ProviderConnectionError(ProviderError):
    """Raised when provider connection fails."""


class ProviderTimeoutError(ProviderError):
    """Raised when provider request times out."""


class ProviderResponseError(ProviderError):
    """Raised when provider returns an invalid response."""


# ==========================================
# AI PROVIDER BASE
# ==========================================

class AIProvider(ABC):
    """
    Nexa AI Provider Contract 2.0.

    Provides a common interface for different
    AI language model providers.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_id: Optional[str] = None,
        timeout: int = 30
    ):
        if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout < 1:
            raise ValueError("Timeout must be a positive integer.")

        if api_key is not None and not isinstance(api_key, str):
            raise TypeError("API key must be a string or None.")

        if model_id is not None and not isinstance(model_id, str):
            raise TypeError("Model ID must be a string or None.")

        self.api_key = api_key
        self.model_id = model_id
        self.timeout = timeout

    @abstractmethod
    def generate_response(
        self,
        message: str,
        conversation_history: Optional[list] = None
    ) -> str:
        """
        Generate a response using the provider.
        """
        pass

    @abstractmethod
    def validate_connection(self) -> bool:
        """
        Validate provider connectivity and configuration.
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """
        Return provider name.
        """
        pass

    def get_model_id(self) -> Optional[str]:
        """Return configured model identifier."""
        return self.model_id

    def get_timeout(self) -> int:
        """Return request timeout in seconds."""
        return self.timeout

    def is_configured(self) -> bool:
        """
        Check whether the provider has the required
        configuration.

        Local providers may override this method.
        """
        return bool(
            isinstance(self.api_key, str)
            and self.api_key.strip()
        )
