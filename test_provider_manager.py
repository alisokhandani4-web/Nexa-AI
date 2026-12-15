
import unittest

from core.ai.provider_manager import ProviderManager
from core.ai.provider_base import AIProvider, ProviderError


class FakeProvider(AIProvider):

    def __init__(self, name="FakeProvider", configured=True, valid=True):
        super().__init__(api_key="TEST_KEY", model_id="test-model")
        self.name = name
        self.configured = configured
        self.valid = valid

    def get_provider_name(self):
        return self.name

    def is_configured(self):
        return self.configured

    def generate_response(self, message, conversation_history=None):
        return "Test response"

    def validate_connection(self):
        if not self.valid:
            raise ProviderError("Test connection error")
        return True


class BrokenProvider(FakeProvider):

    def validate_connection(self):
        raise RuntimeError("Unexpected test error")


class ProviderManagerTests(unittest.TestCase):

    def setUp(self):
        self.manager = ProviderManager()
        self.provider = FakeProvider()

    def test_register_provider(self):
        self.manager.register_provider(self.provider)
        self.assertIn("FakeProvider", self.manager.list_providers())

    def test_duplicate_registration(self):
        self.manager.register_provider(self.provider)

        with self.assertRaises(ValueError):
            self.manager.register_provider(FakeProvider())

    def test_replace_provider(self):
        self.manager.register_provider(self.provider)
        self.manager.set_active_provider("FakeProvider")

        replacement = FakeProvider()
        self.manager.register_provider(replacement, replace=True)

        self.assertIs(
            self.manager.get_active_provider(),
            replacement
        )

    def test_set_active_provider(self):
        self.manager.register_provider(self.provider)

        self.assertTrue(
            self.manager.set_active_provider("FakeProvider")
        )

    def test_invalid_active_provider(self):
        self.assertFalse(
            self.manager.set_active_provider("Unknown")
        )

    def test_remove_provider(self):
        self.manager.register_provider(self.provider)

        self.assertTrue(
            self.manager.remove_provider("FakeProvider")
        )

        self.assertEqual(self.manager.list_providers(), [])

    def test_remove_active_provider(self):
        self.manager.register_provider(self.provider)
        self.manager.set_active_provider("FakeProvider")

        self.manager.remove_provider("FakeProvider")

        self.assertIsNone(self.manager.get_active_provider())

    def test_validate_active_provider(self):
        self.manager.register_provider(self.provider)
        self.manager.set_active_provider("FakeProvider")

        self.assertTrue(
            self.manager.validate_active_provider()
        )

    def test_unconfigured_provider(self):
        provider = FakeProvider(configured=False)

        self.manager.register_provider(provider)
        self.manager.set_active_provider("FakeProvider")

        self.assertFalse(
            self.manager.validate_active_provider()
        )

    def test_provider_error(self):
        provider = FakeProvider(valid=False)

        self.manager.register_provider(provider)
        self.manager.set_active_provider("FakeProvider")

        self.assertFalse(
            self.manager.validate_active_provider()
        )

    def test_unexpected_error(self):
        provider = BrokenProvider()

        self.manager.register_provider(provider)
        self.manager.set_active_provider("FakeProvider")

        self.assertFalse(
            self.manager.validate_active_provider()
        )

    def test_invalid_provider_type(self):
        with self.assertRaises(TypeError):
            self.manager.register_provider("not a provider")

    def test_replace_closes_previous_provider(self):

        class ClosableProvider(FakeProvider):

            def __init__(self):
                super().__init__()
                self.closed = False

            def close(self):
                self.closed = True

        old_provider = ClosableProvider()
        new_provider = FakeProvider()

        self.manager.register_provider(old_provider)
        self.manager.set_active_provider("FakeProvider")

        self.manager.register_provider(
            new_provider,
            replace=True
        )

        self.assertTrue(old_provider.closed)
        self.assertIs(
            self.manager.get_active_provider(),
            new_provider
        )

    def test_remove_closes_provider(self):

        class ClosableProvider(FakeProvider):

            def __init__(self):
                super().__init__()
                self.closed = False

            def close(self):
                self.closed = True

        provider = ClosableProvider()

        self.manager.register_provider(provider)
        self.manager.remove_provider("FakeProvider")

        self.assertTrue(provider.closed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
