
import os
import logging

from .providers.openai_compatible import OpenAICompatibleProvider
from .providers.gemini import GeminiProvider


logger = logging.getLogger(__name__)


class ProviderConfigurationError(Exception):
    """Raised when provider configuration is invalid."""


class ProviderLoader:
    """Load and register configured AI providers."""

    OPENAI_COMPATIBLE_ID = "openai_compatible"
    GEMINI_ID = "gemini"
    OPENROUTER_ID = "openrouter"

    def __init__(self, config_manager, provider_manager, environ=None):
        self.config_manager = config_manager
        self.provider_manager = provider_manager
        self.environ = os.environ if environ is None else environ

    def _get_provider_config(self, provider_id):
        settings = self.config_manager.get_ai_provider_settings()

        if not isinstance(settings, dict):
            raise ProviderConfigurationError(
                "AI provider settings must be a dictionary."
            )

        providers = settings.get("providers", {})

        if not isinstance(providers, dict):
            raise ProviderConfigurationError(
                "Provider settings must be a dictionary."
            )

        return providers.get(provider_id)

    def _get_credentials(self, settings):
        if not isinstance(settings, dict):
            raise ProviderConfigurationError(
                "Provider configuration is invalid."
            )

        api_key_env = settings.get("api_key_env")

        if not isinstance(api_key_env, str) or not api_key_env.strip():
            raise ProviderConfigurationError(
                "API key environment variable is not configured."
            )

        api_key = self.environ.get(api_key_env.strip())

        if not isinstance(api_key, str) or not api_key.strip():
            raise ProviderConfigurationError(
                f"Environment variable '{api_key_env}' is missing."
            )

        return api_key.strip()

    @staticmethod
    def _validate_common_settings(settings):
        model_id = settings.get("model_id")
        timeout = settings.get("timeout", 30)

        if not isinstance(model_id, str) or not model_id.strip():
            raise ProviderConfigurationError(
                "Provider model ID is missing."
            )

        if (
            not isinstance(timeout, int)
            or isinstance(timeout, bool)
            or timeout < 1
        ):
            raise ProviderConfigurationError(
                "Provider timeout must be a positive integer."
            )

        return model_id.strip(), timeout

    def _load_openai_compatible_provider(self, provider_id):
        settings = self._get_provider_config(provider_id)

        if settings is None:
            return False

        api_key = self._get_credentials(settings)
        model_id, timeout = self._validate_common_settings(settings)

        base_url = settings.get("base_url")

        if not isinstance(base_url, str) or not base_url.strip():
            raise ProviderConfigurationError(
                "Provider base URL is missing."
            )

        provider = OpenAICompatibleProvider(
            api_key=api_key,
            base_url=base_url,
            model_id=model_id,
            timeout=timeout
        )

        self.provider_manager.register_provider(
            provider,
            name=provider_id,
            replace=True
        )

        return True

    def load_openai_compatible(self):
        return self._load_openai_compatible_provider(
            self.OPENAI_COMPATIBLE_ID
        )

    def load_openrouter(self):
        return self._load_openai_compatible_provider(
            self.OPENROUTER_ID
        )

    def load_gemini(self):
        settings = self._get_provider_config(self.GEMINI_ID)

        if settings is None:
            return False

        api_key = self._get_credentials(settings)
        model_id, timeout = self._validate_common_settings(settings)

        provider = GeminiProvider(
            api_key=api_key,
            model_id=model_id,
            timeout=timeout
        )

        self.provider_manager.register_provider(
            provider,
            name=self.GEMINI_ID,
            replace=True
        )

        return True

    def load_configured_providers(self):
        loaded = []

        providers = (
            (self.OPENAI_COMPATIBLE_ID, self.load_openai_compatible),
            (self.GEMINI_ID, self.load_gemini),
            (self.OPENROUTER_ID, self.load_openrouter),
        )

        for provider_id, loader in providers:
            try:
                if loader():
                    loaded.append(provider_id)

            except ProviderConfigurationError as error:
                logger.warning(
                    "Could not load provider '%s': %s",
                    provider_id,
                    error
                )

        return loaded

    def restore_active_provider(self):
        return self.provider_manager.load_from_config(
            self.config_manager
        )
