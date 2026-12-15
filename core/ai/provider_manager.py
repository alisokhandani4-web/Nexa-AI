
from typing import Optional

from .provider_base import AIProvider


class ProviderManager:
    """
    Manage and persist multiple AI providers in Nexa AI.
    """

    def __init__(self):
        self.providers: dict[str, AIProvider] = {}
        self.active_provider: Optional[AIProvider] = None

    @staticmethod
    def _normalize_name(name: str) -> str:
        if not isinstance(name, str):
            raise TypeError("Provider name must be a string.")

        normalized = name.strip()

        if not normalized:
            raise ValueError("Provider name cannot be empty.")

        return normalized

    def _close_provider(self, provider: AIProvider) -> None:
        """Close provider resources when supported."""

        # Do not close a provider still registered under another name.
        if any(
            registered is provider
            for registered in self.providers.values()
        ):
            return

        close = getattr(provider, "close", None)

        if callable(close):
            try:
                close()
            except Exception:
                pass

    def register_provider(
        self,
        provider: AIProvider,
        name: Optional[str] = None,
        replace: bool = False
    ) -> None:
        """Register or replace an AI provider."""

        if not isinstance(provider, AIProvider):
            raise TypeError(
                "Provider must inherit from AIProvider."
            )

        if not isinstance(replace, bool):
            raise TypeError("Replace must be a boolean.")

        provider_name = (
            provider.get_provider_name()
            if name is None
            else name
        )

        provider_name = self._normalize_name(provider_name)

        previous_provider = self.providers.get(provider_name)

        if previous_provider is not None and not replace:
            raise ValueError(
                f"Provider '{provider_name}' is already registered."
            )

        if previous_provider is provider:
            return

        self.providers[provider_name] = provider

        if self.active_provider is previous_provider and previous_provider is not None:
            self.active_provider = provider

        if previous_provider is not None:
            self._close_provider(previous_provider)

    def set_active_provider(self, name: str) -> bool:
        """Select an active provider."""

        try:
            name = self._normalize_name(name)
        except (TypeError, ValueError):
            return False

        provider = self.providers.get(name)

        if provider is None:
            return False

        self.active_provider = provider
        return True

    def get_active_provider(self) -> Optional[AIProvider]:
        return self.active_provider

    def get_provider(self, name: str) -> Optional[AIProvider]:
        if not isinstance(name, str):
            return None

        return self.providers.get(name.strip())

    def list_providers(self) -> list[str]:
        return list(self.providers.keys())

    def remove_provider(self, name: str) -> bool:
        if not isinstance(name, str) or not name.strip():
            return False

        name = name.strip()
        provider = self.providers.pop(name, None)

        if provider is None:
            return False

        if self.active_provider is provider:
            self.active_provider = None

        self._close_provider(provider)

        return True

    def has_active_provider(self) -> bool:
        return self.active_provider is not None

    def validate_active_provider(self) -> bool:
        """Validate the active provider connection."""

        provider = self.get_active_provider()

        if provider is None:
            return False

        try:
            if not provider.is_configured():
                return False

            return provider.validate_connection()

        except Exception:
            return False

    def save_to_config(self, config_manager) -> None:
        """
        Save provider selection and non-secret settings.
        API credentials must remain in environment variables.
        """

        current = config_manager.get_ai_provider_settings()

        current["active_provider"] = next(
            (
                name
                for name, provider in self.providers.items()
                if provider is self.active_provider
            ),
            None
        )

        config_manager.set_ai_provider_settings(current)

    def load_from_config(self, config_manager) -> bool:
        """
        Restore the previously selected provider.
        Providers must be registered before loading.
        """

        settings = config_manager.get_ai_provider_settings()
        active_name = settings.get("active_provider")

        if not active_name:
            self.active_provider = None
            return False

        return self.set_active_provider(active_name)
