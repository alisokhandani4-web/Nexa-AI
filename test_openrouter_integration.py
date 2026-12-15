
from copy import deepcopy

from core.config import ConfigManager
from core.ai.provider_manager import ProviderManager
from core.ai.provider_loader import ProviderLoader
from core.ai.engine import AIEngine
from core.ai.conversation import ConversationManager


class FakeResponse:
    """Simulate an OpenRouter HTTP response."""

    def __init__(self, content):
        self.ok = True
        self.status_code = 200
        self.content = content

    def json(self):
        return {
            "choices": [
                {
                    "message": {
                        "content": self.content
                    }
                }
            ]
        }


class TestOpenRouterIntegration:

    def test_openrouter_full_lifecycle(
        self,
        tmp_path,
        monkeypatch
    ):
        # ======================================
        # CONFIGURATION
        # ======================================

        config = ConfigManager()

        config.config_dir = tmp_path
        config.config_file = tmp_path / "config.json"
        config.config = deepcopy(config.default_config)

        config.set_ai_provider_settings({
            "active_provider": None,
            "providers": {
                "openrouter": {
                    "api_key_env": "OPENROUTER_API_KEY",
                    "base_url": "https://openrouter.ai/api/v1",
                    "model_id": "test-model",
                    "timeout": 30
                }
            }
        })

        environment = {
            "OPENROUTER_API_KEY": "test-key"
        }

        # Ensure API key is not saved in config.
        saved_config = config.config_file.read_text(
            encoding="utf-8"
        )

        assert "test-key" not in saved_config

        # ======================================
        # PROVIDER LOADING
        # ======================================

        manager = ProviderManager()

        loader = ProviderLoader(
            config,
            manager,
            environ=environment
        )

        assert loader.load_openrouter() is True
        assert "openrouter" in manager.list_providers()

        assert manager.set_active_provider("openrouter")

        manager.save_to_config(config)

        assert (
            config.get_ai_provider_settings()["active_provider"]
            == "openrouter"
        )

        # ======================================
        # RESTART SIMULATION
        # ======================================

        new_manager = ProviderManager()

        new_loader = ProviderLoader(
            config,
            new_manager,
            environ=environment
        )

        assert new_loader.load_openrouter() is True
        assert new_loader.restore_active_provider() is True

        active = new_manager.get_active_provider()

        assert active is not None
        assert active.get_model_id() == "test-model"
        assert active.is_configured()

        # ======================================
        # MOCK HTTP REQUEST
        # ======================================

        requests_received = []

        responses = [
            "پاسخ آزمایشی اول",
            "پاسخ آزمایشی دوم"
        ]

        def fake_post(url, headers, json, timeout):
            requests_received.append({
                "url": url,
                "headers": headers,
                "payload": json,
                "timeout": timeout
            })

            return FakeResponse(
                responses[len(requests_received) - 1]
            )

        monkeypatch.setattr(
            active.session,
            "post",
            fake_post
        )

        # ======================================
        # CONVERSATION MANAGER
        # ======================================

        conversation_manager = ConversationManager(
            db_path=str(tmp_path / "conversations.db"),
            max_messages=20,
            history_enabled=True
        )

        engine = AIEngine(
            provider_manager=new_manager,
            conversation_manager=conversation_manager
        )

        # ======================================
        # FIRST AI REQUEST
        # ======================================

        first_response = engine.generate_response(
            message="سلام نکسا",
            user_id="user-1"
        )

        assert first_response == "پاسخ آزمایشی اول"
        assert len(requests_received) == 1

        first_payload = requests_received[0]["payload"]

        assert first_payload["model"] == "test-model"
        assert first_payload["messages"] == [
            {
                "role": "user",
                "content": "سلام نکسا"
            }
        ]

        # ======================================
        # HISTORY VALIDATION
        # ======================================

        history = conversation_manager.get_history("user-1")

        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[0]["content"] == "سلام نکسا"
        assert history[1]["role"] == "assistant"
        assert history[1]["content"] == "پاسخ آزمایشی اول"

        # ======================================
        # SECOND AI REQUEST
        # ======================================

        second_response = engine.generate_response(
            message="حالت چطور است؟",
            user_id="user-1"
        )

        assert second_response == "پاسخ آزمایشی دوم"
        assert len(requests_received) == 2

        second_payload = requests_received[1]["payload"]

        assert second_payload["model"] == "test-model"

        messages = second_payload["messages"]

        assert len(messages) == 3
        assert messages[0]["content"] == "سلام نکسا"
        assert messages[1]["content"] == "پاسخ آزمایشی اول"
        assert messages[2]["content"] == "حالت چطور است؟"

        # ======================================
        # FINAL HISTORY VALIDATION
        # ======================================

        final_history = conversation_manager.get_history("user-1")

        assert len(final_history) == 4

        assert final_history[2]["role"] == "user"
        assert final_history[2]["content"] == "حالت چطور است؟"

        assert final_history[3]["role"] == "assistant"
        assert final_history[3]["content"] == "پاسخ آزمایشی دوم"

        # ======================================
        # USER ISOLATION
        # ======================================

        other_user_history = conversation_manager.get_history(
            "user-2"
        )

        assert other_user_history == []

        # ======================================
        # HTTP CONFIGURATION
        # ======================================

        assert all(
            request["url"]
            == "https://openrouter.ai/api/v1/chat/completions"
            for request in requests_received
        )

        assert all(
            request["timeout"] == 30
            for request in requests_received
        )

        active.close()
