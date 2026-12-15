
import unittest
from unittest.mock import Mock
from requests.exceptions import Timeout, ConnectionError

from core.ai.providers.openai_compatible import (
    OpenAICompatibleProvider
)

from core.ai.provider_base import (
    ProviderConnectionError,
    ProviderTimeoutError,
    ProviderResponseError
)


API_KEY = "TEST_ONLY_KEY"


class FakeResponse:

    def __init__(self, data=None, status_code=200):
        self.data = data or {}
        self.status_code = status_code
        self.ok = 200 <= status_code < 300

    def json(self):
        if isinstance(self.data, Exception):
            raise self.data
        return self.data


def create_provider():
    provider = OpenAICompatibleProvider(
        api_key=API_KEY,
        base_url="https://example.test/v1/",
        model_id="test-model",
        timeout=10
    )

    provider.session.post = Mock()
    return provider


class OpenAICompatibleTests(unittest.TestCase):

    def setUp(self):
        self.provider = create_provider()

    def tearDown(self):
        self.provider.close()

    def test_provider_configuration(self):
        self.assertTrue(self.provider.is_configured())
        self.assertEqual(
            self.provider.get_provider_name(),
            "OpenAICompatibleProvider"
        )
        self.assertEqual(
            self.provider.get_model_id(),
            "test-model"
        )
        self.assertEqual(self.provider.get_timeout(), 10)

    def test_endpoint_and_headers(self):
        self.assertEqual(
            self.provider.endpoint,
            "https://example.test/v1/chat/completions"
        )

        headers = self.provider.get_headers()

        self.assertEqual(
            headers["Authorization"],
            f"Bearer {API_KEY}"
        )

        self.assertEqual(
            headers["Content-Type"],
            "application/json"
        )

    def test_build_messages(self):
        history = [
            {"role": "user", "content": "سلام"},
            {"role": "assistant", "content": "سلام!"},
            {"role": "system", "content": "ignored"},
            {"role": "user", "content": ""}
        ]

        messages = self.provider.build_messages(
            "حالت چطوره؟",
            history
        )

        self.assertEqual(len(messages), 3)
        self.assertEqual(messages[-1]["content"], "حالت چطوره؟")
        self.assertEqual(messages[-1]["role"], "user")

    def test_successful_generation(self):
        self.provider.session.post.return_value = FakeResponse({
            "choices": [
                {
                    "message": {
                        "content": "سلام! من Nexa AI هستم."
                    }
                }
            ]
        })

        result = self.provider.generate_response("سلام")

        self.assertEqual(
            result,
            "سلام! من Nexa AI هستم."
        )

        self.provider.session.post.assert_called_once()

    def test_timeout_handling(self):
        self.provider.session.post.side_effect = Timeout()

        with self.assertRaises(ProviderTimeoutError):
            self.provider.generate_response("سلام")

    def test_connection_error_handling(self):
        self.provider.session.post.side_effect = ConnectionError()

        with self.assertRaises(ProviderConnectionError):
            self.provider.generate_response("سلام")

    def test_http_error_handling(self):
        self.provider.session.post.return_value = FakeResponse(
            {"error": "Unauthorized"},
            status_code=401
        )

        with self.assertRaises(ProviderResponseError):
            self.provider.generate_response("سلام")

    def test_invalid_json_handling(self):
        self.provider.session.post.return_value = FakeResponse(
            ValueError("Invalid JSON")
        )

        with self.assertRaises(ProviderResponseError):
            self.provider.generate_response("سلام")

    def test_invalid_response_structure(self):
        self.provider.session.post.return_value = FakeResponse({
            "unexpected": "structure"
        })

        with self.assertRaises(ProviderResponseError):
            self.provider.generate_response("سلام")

    def test_empty_response_content(self):
        self.provider.session.post.return_value = FakeResponse({
            "choices": [
                {
                    "message": {
                        "content": "   "
                    }
                }
            ]
        })

        with self.assertRaises(ProviderResponseError):
            self.provider.generate_response("سلام")

    def test_empty_message(self):
        with self.assertRaises(ValueError):
            self.provider.generate_response("   ")

    def test_validate_connection(self):
        self.provider.session.post.return_value = FakeResponse({
            "choices": [
                {
                    "message": {
                        "content": "OK"
                    }
                }
            ]
        })

        result = self.provider.validate_connection()

        self.assertTrue(result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
