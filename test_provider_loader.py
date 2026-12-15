
import unittest
from unittest.mock import patch

from core.ai.provider_loader import (
    ProviderLoader,
    ProviderConfigurationError
)

from core.ai.provider_manager import ProviderManager
from core.ai.provider_base import AIProvider
from core.config import ConfigManager


class ProviderLoaderTests(unittest.TestCase):

    def setUp(self):
        self.config = ConfigManager.__new__(ConfigManager)

        self.config.config = {
            "ai_provider": {
                "active_provider": None,
                "providers": {
                    "openai_compatible": {
                        "base_url": "https://example.com/v1",
                        "model_id": "test-model",
                        "timeout": 30,
                        "api_key_env": "NEXA_AI_API_KEY"
                    },
                    "openrouter": {
                        "base_url": "https://openrouter.ai/api/v1",
                        "model_id": "test-openrouter-model",
                        "timeout": 30,
                        "api_key_env": "OPENROUTER_API_KEY"
                    },
                    "gemini": {
                        "model_id": "test-gemini-model",
                        "timeout": 30,
                        "api_key_env": "GEMINI_API_KEY"
                    }
                }
            }
        }

        self.manager = ProviderManager()

        self.environment = {
            "NEXA_AI_API_KEY": "test-secret-key",
            "OPENROUTER_API_KEY": "test-openrouter-key",
            "GEMINI_API_KEY": "test-gemini-key"
        }

        self.loader = ProviderLoader(
            config_manager=self.config,
            provider_manager=self.manager,
            environ=self.environment
        )

    # ----------------------------------
    # OPENAI COMPATIBLE TESTS
    # ----------------------------------

    def test_load_provider(self):
        result = self.loader.load_openai_compatible()

        self.assertTrue(result)
        self.assertIsNotNone(
            self.manager.get_provider("openai_compatible")
        )

    def test_missing_api_key(self):
        self.environment.clear()

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_openai_compatible()

    def test_missing_provider_configuration(self):
        self.config.config["ai_provider"]["providers"] = {}

        result = self.loader.load_openai_compatible()

        self.assertFalse(result)

    def test_invalid_timeout(self):
        self.config.config["ai_provider"]["providers"][
            "openai_compatible"
        ]["timeout"] = -1

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_openai_compatible()

    def test_provider_registration_identifier(self):
        self.loader.load_openai_compatible()

        provider = self.manager.get_provider(
            "openai_compatible"
        )

        self.assertIsNotNone(provider)

        self.assertEqual(
            provider.get_provider_name(),
            "OpenAICompatibleProvider"
        )

    def test_loading_does_not_send_request(self):
        with patch(
            "core.ai.providers.openai_compatible.requests.Session.post"
        ) as mocked_post:

            self.loader.load_openai_compatible()

            mocked_post.assert_not_called()

    # ----------------------------------
    # OPENROUTER TESTS
    # ----------------------------------

    def test_load_openrouter_provider(self):
        result = self.loader.load_openrouter()

        self.assertTrue(result)

        provider = self.manager.get_provider("openrouter")

        self.assertIsNotNone(provider)
        self.assertIsInstance(provider, AIProvider)
        self.assertEqual(
            provider.get_provider_name(),
            "OpenAICompatibleProvider"
        )

    def test_openrouter_missing_api_key(self):
        self.environment.pop("OPENROUTER_API_KEY")

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_openrouter()

    def test_openrouter_missing_configuration(self):
        self.config.config["ai_provider"]["providers"].pop(
            "openrouter"
        )

        result = self.loader.load_openrouter()

        self.assertFalse(result)

    def test_openrouter_invalid_timeout(self):
        self.config.config["ai_provider"]["providers"][
            "openrouter"
        ]["timeout"] = 0

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_openrouter()

    def test_openrouter_invalid_model(self):
        self.config.config["ai_provider"]["providers"][
            "openrouter"
        ]["model_id"] = ""

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_openrouter()

    def test_openrouter_missing_base_url(self):
        self.config.config["ai_provider"]["providers"][
            "openrouter"
        ]["base_url"] = ""

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_openrouter()

    def test_openrouter_loading_does_not_send_request(self):
        with patch(
            "core.ai.providers.openai_compatible.requests.Session.post"
        ) as mocked_post:

            self.loader.load_openrouter()

            mocked_post.assert_not_called()

    def test_openrouter_can_be_selected(self):
        self.loader.load_openrouter()

        result = self.manager.set_active_provider("openrouter")

        self.assertTrue(result)

        self.assertEqual(
            self.manager.get_active_provider().get_provider_name(),
            "OpenAICompatibleProvider"
        )

    # ----------------------------------
    # GEMINI TESTS
    # ----------------------------------

    def test_load_gemini_provider(self):
        result = self.loader.load_gemini()

        self.assertTrue(result)

        provider = self.manager.get_provider("gemini")

        self.assertIsNotNone(provider)
        self.assertEqual(
            provider.get_provider_name(),
            "GeminiProvider"
        )

    def test_gemini_missing_api_key(self):
        self.environment.pop("GEMINI_API_KEY")

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_gemini()

    def test_gemini_missing_configuration(self):
        self.config.config["ai_provider"]["providers"].pop("gemini")

        result = self.loader.load_gemini()

        self.assertFalse(result)

    def test_gemini_invalid_timeout(self):
        self.config.config["ai_provider"]["providers"][
            "gemini"
        ]["timeout"] = 0

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_gemini()

    def test_gemini_invalid_model(self):
        self.config.config["ai_provider"]["providers"][
            "gemini"
        ]["model_id"] = ""

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_gemini()

    def test_gemini_registration_identifier(self):
        self.loader.load_gemini()

        provider = self.manager.get_provider("gemini")

        self.assertIsInstance(provider, AIProvider)
        self.assertEqual(
            provider.get_provider_name(),
            "GeminiProvider"
        )

    def test_gemini_loading_does_not_send_request(self):
        with patch(
            "core.ai.providers.gemini.GeminiProvider.generate_response"
        ) as mocked_generate:

            self.loader.load_gemini()

            mocked_generate.assert_not_called()

    # ----------------------------------
    # CONFIGURED PROVIDERS TESTS
    # ----------------------------------

    def test_load_configured_providers(self):
        loaded = self.loader.load_configured_providers()

        self.assertEqual(
            set(loaded),
            {"openai_compatible", "openrouter", "gemini"}
        )

        for provider_id in (
            "openai_compatible",
            "openrouter",
            "gemini"
        ):
            self.assertIsNotNone(
                self.manager.get_provider(provider_id)
            )

    def test_invalid_provider_does_not_prevent_other_provider_loading(self):
        self.config.config["ai_provider"]["providers"][
            "openai_compatible"
        ]["model_id"] = ""

        loaded = self.loader.load_configured_providers()

        self.assertEqual(
            loaded,
            ["gemini", "openrouter"]
        )

        self.assertIsNotNone(
            self.manager.get_provider("gemini")
        )

        self.assertIsNotNone(
            self.manager.get_provider("openrouter")
        )

        self.assertIsNone(
            self.manager.get_provider("openai_compatible")
        )

    def test_gemini_can_be_selected(self):
        self.loader.load_gemini()

        result = self.manager.set_active_provider("gemini")

        self.assertTrue(result)

        self.assertEqual(
            self.manager.get_active_provider().get_provider_name(),
            "GeminiProvider"
        )

    def test_restore_active_provider(self):
        self.config.config["ai_provider"]["active_provider"] = "openrouter"

        self.loader.load_openrouter()

        result = self.loader.restore_active_provider()

        self.assertTrue(result)
        self.assertEqual(
            self.manager.get_active_provider(),
            self.manager.get_provider("openrouter")
        )
    def test_invalid_top_level_provider_settings(self):
        self.config.get_ai_provider_settings = lambda: None

        with self.assertRaises(ProviderConfigurationError):
            self.loader.load_openai_compatible()
    def test_restore_missing_active_provider(self):
        self.config.config["ai_provider"]["active_provider"] = "unknown"

        result = self.loader.restore_active_provider()

        self.assertFalse(result)
        self.assertIsNone(self.manager.get_active_provider())

if __name__ == "__main__":
    unittest.main(verbosity=2)
