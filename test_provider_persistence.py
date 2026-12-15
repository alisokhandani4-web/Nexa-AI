
import tempfile
import unittest
from pathlib import Path

from core.config import ConfigManager
from core.ai.provider_manager import ProviderManager
from core.ai.mock_provider import MockProvider


class ProviderPersistenceTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.config = ConfigManager.__new__(ConfigManager)
        self.config.project_root = Path(self.temp_dir.name)
        self.config.config_dir = Path(self.temp_dir.name)
        self.config.config_file = (
            self.config.config_dir / "config.json"
        )

        self.config.default_config = {
            "ai_provider": {
                "active_provider": None,
                "providers": {}
            }
        }

        self.config.config_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.config.config = {
            "ai_provider": {
                "active_provider": None,
                "providers": {}
            }
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_active_provider(self):
        manager = ProviderManager()
        manager.register_provider(MockProvider())
        manager.set_active_provider("MockProvider")

        manager.save_to_config(self.config)

        settings = self.config.get_ai_provider_settings()

        self.assertEqual(
            settings["active_provider"],
            "MockProvider"
        )

    def test_restore_active_provider(self):
        self.config.set_ai_provider_settings({
            "active_provider": "MockProvider",
            "providers": {}
        })

        manager = ProviderManager()
        manager.register_provider(MockProvider())

        restored = manager.load_from_config(self.config)

        self.assertTrue(restored)
        self.assertEqual(
            manager.get_active_provider().get_provider_name(),
            "MockProvider"
        )

    def test_restore_missing_provider(self):
        self.config.set_ai_provider_settings({
            "active_provider": "UnknownProvider",
            "providers": {}
        })

        manager = ProviderManager()

        restored = manager.load_from_config(self.config)

        self.assertFalse(restored)
        self.assertIsNone(manager.get_active_provider())

    def test_no_active_provider(self):
        manager = ProviderManager()
        manager.register_provider(MockProvider())

        restored = manager.load_from_config(self.config)

        self.assertFalse(restored)
        self.assertIsNone(manager.get_active_provider())


if __name__ == "__main__":
    unittest.main(verbosity=2)
