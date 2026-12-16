
import bale_bot

from core.ai.engine import AIEngine
from core.ai.mock_provider import MockProvider
from core.ai.provider_manager import ProviderManager
from core.ai.conversation import ConversationManager
from core.gateway import NexaGateway


def create_test_gateway(db_path, admin_authorizer=None):
    conversation_manager = ConversationManager(
        db_path=str(db_path),
        max_messages=20,
        history_enabled=True
    )

    provider_manager = ProviderManager()
    mock_provider = MockProvider()

    provider_manager.register_provider(mock_provider)
    provider_manager.set_active_provider("MockProvider")

    ai_engine = AIEngine(
        provider_manager=provider_manager,
        conversation_manager=conversation_manager
    )

    gateway = NexaGateway(
        research_service=None,
        ai_engine=ai_engine,
        provider_manager=provider_manager,
        admin_authorizer=admin_authorizer
    )

    return gateway, conversation_manager, provider_manager


def test_bale_message_to_gateway_and_back(tmp_path, monkeypatch):
    gateway, conversation_manager, _ = create_test_gateway(
        tmp_path / "bale_integration.db"
    )

    sent_messages = []

    def fake_send_message(chat_id, text):
        sent_messages.append({
            "chat_id": chat_id,
            "text": text
        })
        return True

    monkeypatch.setattr(bale_bot, "gateway", gateway)
    monkeypatch.setattr(bale_bot, "send_message", fake_send_message)

    test_chat_id = 123456
    test_user_id = 789012

    incoming_message = {
        "chat": {"id": test_chat_id},
        "from": {"id": test_user_id},
        "text": "سلام Nexa"
    }

    bale_bot.handle_message(incoming_message)

    assert len(sent_messages) == 1
    assert sent_messages[0]["chat_id"] == test_chat_id
    assert "سلام Nexa" in sent_messages[0]["text"]
    assert "MockProvider" in sent_messages[0]["text"]

    history = conversation_manager.get_history(str(test_user_id))
    chat_history = conversation_manager.get_history(str(test_chat_id))

    assert len(chat_history) == 0



    assert len(history) == 2
    assert history[0]["content"] == "سلام Nexa"
    assert "سلام Nexa" in history[1]["content"]


def test_bale_admin_auth_uses_sender_id_not_group_id(
    tmp_path,
    monkeypatch
):
    """Admin authorization must use sender ID, not group chat ID."""

    authorized_ids = []

    def admin_authorizer(user_id):
        authorized_ids.append(user_id)
        return user_id == "789012"

    gateway, _, _ = create_test_gateway(
        tmp_path / "group_security.db",
        admin_authorizer=admin_authorizer
    )

    sent_messages = []

    def fake_send_message(chat_id, text):
        sent_messages.append({
            "chat_id": chat_id,
            "text": text
        })
        return True

    monkeypatch.setattr(bale_bot, "gateway", gateway)
    monkeypatch.setattr(bale_bot, "send_message", fake_send_message)

    group_chat_id = 123456
    admin_user_id = 789012

    incoming_message = {
        "chat": {"id": group_chat_id},
        "from": {"id": admin_user_id},
        "text": "/provider list"
    }

    bale_bot.handle_message(incoming_message)

    assert authorized_ids == [str(admin_user_id)]
    assert len(sent_messages) == 1
    assert sent_messages[0]["chat_id"] == group_chat_id
    assert "MockProvider" in sent_messages[0]["text"]


def test_bale_missing_sender_id_cannot_access_admin_commands(
    tmp_path,
    monkeypatch
):
    """Missing sender identity must not grant administrative access."""

    gateway, _, _ = create_test_gateway(
        tmp_path / "missing_sender.db",
        admin_authorizer=lambda user_id: True
    )

    sent_messages = []

    def fake_send_message(chat_id, text):
        sent_messages.append({
            "chat_id": chat_id,
            "text": text
        })
        return True

    monkeypatch.setattr(bale_bot, "gateway", gateway)
    monkeypatch.setattr(bale_bot, "send_message", fake_send_message)

    incoming_message = {
        "chat": {"id": 123456},
        "text": "/provider list"
    }

    bale_bot.handle_message(incoming_message)

    assert len(sent_messages) == 1
    assert "دسترسی غیرمجاز" in sent_messages[0]["text"]



def test_failed_update_is_saved_before_offset_advances(
    monkeypatch,
    tmp_path
):
    """A failed update must be saved before advancing the offset."""

    from core.dead_letter_queue import DeadLetterQueue

    received_offsets = []

    update = {
        "update_id": 41,
        "message": {
            "chat": {"id": 123456},
            "from": {"id": 789012},
            "text": "سلام"
        }
    }

    test_queue = DeadLetterQueue(
        tmp_path / "dead_letters.db"
    )

    def fake_get_updates(offset=None):
        received_offsets.append(offset)

        if len(received_offsets) == 1:
            return [update]

        raise KeyboardInterrupt

    def fake_handle_message(message):
        raise RuntimeError("Simulated processing failure")

    monkeypatch.setattr(bale_bot, "TOKEN", "test-token")
    monkeypatch.setattr(bale_bot, "get_updates", fake_get_updates)
    monkeypatch.setattr(bale_bot, "handle_message", fake_handle_message)
    monkeypatch.setattr(bale_bot, "dead_letter_queue", test_queue)
    monkeypatch.setattr(bale_bot.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(bale_bot.session, "close", lambda: None)

    bale_bot.run_bot()

    assert received_offsets == [None, 42]

    failed_update = test_queue.get(41)

    assert failed_update is not None
    assert failed_update["payload"] == update
    assert failed_update["attempts"] == 4
