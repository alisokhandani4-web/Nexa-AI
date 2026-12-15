
import tempfile
from pathlib import Path

from core.ai.provider_base import AIProvider
from core.ai.provider_manager import ProviderManager
from core.ai.engine import AIEngine
from core.ai.conversation import ConversationManager
from core.ai.mock_provider import MockProvider


class FakeProvider(AIProvider):

    def generate_response(self, message, conversation_history=None):
        return f"پاسخ آزمایشی: {message}"

    def validate_connection(self):
        return True

    def get_provider_name(self):
        return "FakeProvider"


def create_conversation_manager(
    db_path,
    max_messages=20,
    history_enabled=True
):
    return ConversationManager(
        db_path=str(db_path),
        max_messages=max_messages,
        history_enabled=history_enabled
    )


def test_engine_without_provider():
    manager = ProviderManager()
    engine = AIEngine(manager)

    result = engine.generate_response("سلام")

    assert "پیکربندی نشده" in result


def test_engine_with_provider():
    manager = ProviderManager()
    provider = FakeProvider(api_key="test-key")

    manager.register_provider(provider)
    assert manager.set_active_provider("FakeProvider") is True

    engine = AIEngine(manager)

    result = engine.generate_response("سلام")

    assert result == "پاسخ آزمایشی: سلام"


def test_engine_with_mock_provider():
    manager = ProviderManager()
    provider = MockProvider()

    manager.register_provider(provider)
    assert manager.set_active_provider("MockProvider") is True

    engine = AIEngine(manager)

    result = engine.generate_response("سلام Nexa")

    assert "MockProvider فعال است" in result
    assert "سلام Nexa" in result
    assert "مدل هوش مصنوعی واقعی" in result


def test_conversation_isolation():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        conversations = create_conversation_manager(db_path)

        conversations.add_message("user_1", "user", "سلام")
        conversations.add_message("user_1", "assistant", "سلام!")

        conversations.add_message("user_2", "user", "درود")

        history_1 = conversations.get_history("user_1")
        history_2 = conversations.get_history("user_2")

        assert len(history_1) == 2
        assert len(history_2) == 1

        assert history_1[0]["content"] == "سلام"
        assert history_2[0]["content"] == "درود"


def test_conversation_limit():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        conversations = create_conversation_manager(
            db_path,
            max_messages=3
        )

        for i in range(5):
            conversations.add_message(
                "user_1",
                "user",
                f"پیام {i}"
            )

        history = conversations.get_history("user_1")

        assert len(history) == 3
        assert history[0]["content"] == "پیام 2"
        assert history[-1]["content"] == "پیام 4"


def test_clear_history():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        conversations = create_conversation_manager(db_path)

        conversations.add_message("user_1", "user", "سلام")

        assert conversations.clear_history("user_1") is True
        assert conversations.get_history("user_1") == []


def test_engine_conversation_persistence():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"

        conversations = create_conversation_manager(
            db_path,
            history_enabled=True
        )

        manager = ProviderManager()
        manager.register_provider(FakeProvider(api_key="test-key"))
        manager.set_active_provider("FakeProvider")

        engine = AIEngine(
            manager,
            conversation_manager=conversations
        )

        result = engine.generate_response(
            "سلام",
            user_id="user_1"
        )

        history = conversations.get_history("user_1")

        assert result == "پاسخ آزمایشی: سلام"
        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"


def test_disabled_history_is_not_saved():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"

        conversations = create_conversation_manager(
            db_path,
            history_enabled=False
        )

        manager = ProviderManager()
        manager.register_provider(FakeProvider(api_key="test-key"))
        manager.set_active_provider("FakeProvider")

        engine = AIEngine(
            manager,
            conversation_manager=conversations
        )

        result = engine.generate_response(
            "سلام",
            user_id="user_1"
        )

        assert result == "پاسخ آزمایشی: سلام"

        # بررسی پایگاه داده با فعال‌کردن مجدد تاریخچه
        reopened = create_conversation_manager(
            db_path,
            history_enabled=True
        )

        assert reopened.get_history("user_1") == []


if __name__ == "__main__":
    tests = [
        test_engine_without_provider,
        test_engine_with_provider,
        test_engine_with_mock_provider,
        test_conversation_isolation,
        test_conversation_limit,
        test_clear_history,
        test_engine_conversation_persistence,
        test_disabled_history_is_not_saved
    ]

    for test in tests:
        test()
        print(f"[PASS] {test.__name__}")

    print("\nAll AI Engine tests passed.")
