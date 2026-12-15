
import json
import tempfile
import unittest

from pathlib import Path
from core.config import ConfigManager


class ConfigManagerTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.manager = ConfigManager.__new__(ConfigManager)
        self.manager.project_root = Path(self.temp_dir.name)
        self.manager.config_dir = self.manager.project_root / "data"
        self.manager.config_file = self.manager.config_dir / "config.json"

        self.manager.default_config = {
            "app_name": "Nexa AI",
            "version": "1.0.0",
            "language": "fa",
            "max_search_results": 5,
            "reports_directory": "reports",
            "history_enabled": True,
            "auto_save_reports": True,
            "ai_history_enabled": False,
            "ai_provider": {
                "active_provider": None,
                "providers": {}
            }
        }

        self.manager.config_dir.mkdir(parents=True, exist_ok=True)
        self.manager.config = self.manager.load()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_default_provider_settings(self):
        settings = self.manager.get_ai_provider_settings()

        self.assertIsNone(settings["active_provider"])
        self.assertEqual(settings["providers"], {})

    def test_save_provider_settings(self):
        settings = {
            "active_provider": "TestProvider",
            "providers": {
                "TestProvider": {
                    "base_url": "https://example.test/v1",
                    "model_id": "test-model",
                    "timeout": 30
                }
            }
        }

        self.manager.set_ai_provider_settings(settings)

        self.assertEqual(
            self.manager.get("ai_provider")["active_provider"],
            "TestProvider"
        )

    def test_reload_provider_settings(self):
        settings = {
            "active_provider": "TestProvider",
            "providers": {
                "TestProvider": {
                    "base_url": "https://example.test/v1",
                    "model_id": "test-model",
                    "timeout": 30
                }
            }
        }

        self.manager.set_ai_provider_settings(settings)

        reloaded = ConfigManager.__new__(ConfigManager)
        reloaded.project_root = self.manager.project_root
        reloaded.config_dir = self.manager.config_dir
        reloaded.config_file = self.manager.config_file
        reloaded.default_config = self.manager.default_config
        reloaded.config = reloaded.load()

        self.assertEqual(
            reloaded.get_ai_provider_settings(),
            settings
        )

    def test_multiple_providers(self):
        settings = {
            "active_provider": "ProviderA",
            "providers": {
                "ProviderA": {"model_id": "model-a"},
                "ProviderB": {"model_id": "model-b"}
            }
        }

        self.manager.set_ai_provider_settings(settings)

        self.assertEqual(
            len(self.manager.get_ai_provider_settings()["providers"]),
            2
        )

    def test_api_key_is_rejected(self):
        settings = {
            "active_provider": "TestProvider",
            "providers": {
                "TestProvider": {
                    "api_key": "TEST_SECRET"
                }
            }
        }

        with self.assertRaises(ValueError):
            self.manager.set_ai_provider_settings(settings)

    def test_old_settings_are_preserved(self):
        self.manager.set("max_search_results", 8)

        self.assertEqual(
            self.manager.get("max_search_results"),
            8
        )

    def test_settings_are_returned_as_copy(self):
        settings = self.manager.get_ai_provider_settings()
        settings["active_provider"] = "Changed"

        self.assertIsNone(
            self.manager.get_ai_provider_settings()["active_provider"]
        )

    def test_invalid_providers_structure(self):
        settings = {
            "active_provider": None,
            "providers": []
        }

        with self.assertRaises(ValueError):
            self.manager.set_ai_provider_settings(settings)

    def test_invalid_provider_config_type(self):
        settings = {
            "active_provider": "Gemini",
            "providers": {
                "Gemini": "invalid"
            }
        }

        with self.assertRaises(ValueError):
            self.manager.set_ai_provider_settings(settings)

    def test_empty_provider_name(self):
        settings = {
            "active_provider": None,
            "providers": {
                "": {
                    "model_id": "test-model"
                }
            }
        }

        with self.assertRaises(ValueError):
            self.manager.set_ai_provider_settings(settings)

    def test_nested_secret_is_rejected(self):
        settings = {
            "active_provider": "Gemini",
            "providers": {
                "Gemini": {
                    "options": {
                        "api_key": "TEST_SECRET"
                    }
                }
            }
        }

        with self.assertRaises(ValueError):
            self.manager.set_ai_provider_settings(settings)


if __name__ == "__main__":
    unittest.main(verbosity=2)
