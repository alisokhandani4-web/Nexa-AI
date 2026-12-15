
import pytest

from core.ai.providers.gemini import GeminiProvider
from core.ai.provider_base import (
    ProviderConnectionError,
    ProviderTimeoutError,
    ProviderResponseError,
)


class FakeResponse:
    def __init__(self, text):
        self.text = text


class FakeModels:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.last_request = None

    def generate_content(self, model, contents):
        self.last_request = {
            "model": model,
            "contents": contents,
        }

        if self.error:
            raise self.error

        return self.response


class FakeClient:
    def __init__(self, response=None, error=None):
        self.models = FakeModels(response, error)
        self.closed = False

    def close(self):
        self.closed = True


@pytest.fixture
def fake_client():
    return FakeClient(response=FakeResponse("Hello from Gemini"))


def test_provider_initialization(fake_client):
    provider = GeminiProvider(
        api_key="test-key",
        model_id="test-model",
        client=fake_client,
    )

    assert provider.get_provider_name() == "GeminiProvider"
    assert provider.get_model_id() == "test-model"
    assert provider.is_configured()


def test_provider_rejects_empty_message(fake_client):
    provider = GeminiProvider(
        api_key="test-key",
        model_id="test-model",
        client=fake_client,
    )

    with pytest.raises(ValueError):
        provider.generate_response("   ")


def test_generate_response(fake_client):
    provider = GeminiProvider(
        api_key="test-key",
        model_id="test-model",
        client=fake_client,
    )

    result = provider.generate_response("Hello")

    assert result == "Hello from Gemini"
    assert fake_client.models.last_request["model"] == "test-model"


def test_conversation_history(fake_client):
    provider = GeminiProvider(
        api_key="test-key",
        model_id="test-model",
        client=fake_client,
    )

    history = [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
    ]

    provider.generate_response("How are you?", history)

    contents = fake_client.models.last_request["contents"]

    assert len(contents) == 3
    assert contents[0].role == "user"
    assert contents[1].role == "model"
    assert contents[2].role == "user"


def test_empty_response_raises_error():
    client = FakeClient(response=FakeResponse(""))

    provider = GeminiProvider(
        api_key="test-key",
        model_id="test-model",
        client=client,
    )

    with pytest.raises(ProviderResponseError):
        provider.generate_response("Hello")


def test_timeout_error_mapping():
    import httpx2

    client = FakeClient(error=httpx2.ReadTimeout("timeout"))

    provider = GeminiProvider(
        api_key="test-key",
        model_id="test-model",
        client=client,
    )

    with pytest.raises(ProviderTimeoutError):
        provider.generate_response("Hello")


def test_connection_error_mapping():
    import httpx2

    client = FakeClient(error=httpx2.ConnectError("connection failed"))

    provider = GeminiProvider(
        api_key="test-key",
        model_id="test-model",
        client=client,
    )

    with pytest.raises(ProviderConnectionError):
        provider.generate_response("Hello")


def test_close_client(fake_client):
    provider = GeminiProvider(
        api_key="test-key",
        model_id="test-model",
        client=fake_client,
    )

    provider.close()

    assert fake_client.closed
