
import tempfile
from pathlib import Path

from core.ai.engine import AIEngine
from core.ai.provider_base import AIProvider
from core.ai.provider_manager import ProviderManager
from core.ai.conversation import ConversationManager


class MockProvider(AIProvider):

    def __init__(self):
        super().__init__(api_key="test-key")
        self.received_histories = []

    def generate_response(self, message, conversation_history=None):
        history = conversation_history or []
        self.received_histories.append(list(history))
        return f"پاسخ آزمایشی به: {message}"

    def validate_connection(self):
        return True

    def get_provider_name(self):
        return "MockProvider"


def run_tests():

    with tempfile.TemporaryDirectory() as temp_dir:

        db_path = Path(temp_dir) / "integration.db"

        conversation_manager = ConversationManager(
            db_path=str(db_path),
            max_messages=20,
            history_enabled=True
        )

        provider_manager = ProviderManager()
        provider = MockProvider()

        provider_manager.register_provider(provider)
        provider_manager.set_active_provider("MockProvider")

        engine = AIEngine(
            provider_manager=provider_manager,
            conversation_manager=conversation_manager
        )

        # Test 1: First message
        response = engine.generate_response(
            message="سلام",
            user_id="user_1"
        )

        assert response == "پاسخ آزمایشی به: سلام"
        assert len(conversation_manager.get_history("user_1")) == 2
        print("[PASS] First message and response storage")

        # Test 2: Previous history reaches provider
        engine.generate_response(
            message="حالت چطور است؟",
            user_id="user_1"
        )

        received = provider.received_histories[-1]

        assert len(received) == 2
        assert received[0]["content"] == "سلام"
        assert received[1]["content"] == "پاسخ آزمایشی به: سلام"
        print("[PASS] Previous history sent to provider")

        # Test 3: User isolation
        engine.generate_response(
            message="پیام کاربر دوم",
            user_id="user_2"
        )

        assert len(conversation_manager.get_history("user_2")) == 2
        assert len(conversation_manager.get_history("user_1")) == 4
        print("[PASS] User conversation isolation")

        # Test 4: Persistence after manager restart
        new_manager = ConversationManager(
            db_path=str(db_path),
            history_enabled=True
        )

        restored_history = new_manager.get_history("user_1")

        assert len(restored_history) == 4
        print("[PASS] Conversation persistence")

    print("\nAll AI integration tests passed.")


if __name__ == "__main__":
    run_tests()
