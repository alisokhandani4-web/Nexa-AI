
import pytest

from core.ai.conversation import ConversationManager


def test_message_storage(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db"),
        max_messages=4
    )

    assert manager.add_message("user_1", "user", "سلام") is True
    assert manager.add_message(
        "user_1", "assistant", "سلام!"
    ) is True

    history = manager.get_history("user_1")

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"


def test_user_isolation(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    manager.add_message("user_1", "user", "پیام اول")
    manager.add_message("user_2", "user", "پیام دوم")

    assert len(manager.get_history("user_1")) == 1
    assert len(manager.get_history("user_2")) == 1


def test_message_limit(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db"),
        max_messages=4
    )

    for i in range(5):
        manager.add_message("user_1", "user", f"پیام {i}")

    history = manager.get_history("user_1")

    assert len(history) == 4
    assert history[-1]["content"] == "پیام 4"
    assert history[0]["content"] == "پیام 1"


def test_sqlite_persistence(tmp_path):
    db_path = str(tmp_path / "test.db")

    manager = ConversationManager(db_path=db_path)
    manager.add_message("user_1", "user", "پیام ماندگار")

    new_manager = ConversationManager(db_path=db_path)

    assert len(new_manager.get_history("user_1")) == 1
    assert new_manager.get_history("user_1")[0]["content"] == "پیام ماندگار"


def test_clear_user_history(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    manager.add_message("user_1", "user", "پیام اول")
    manager.add_message("user_2", "user", "پیام دوم")

    assert manager.clear_history("user_1") is True
    assert manager.get_history("user_1") == []
    assert len(manager.get_history("user_2")) == 1


def test_clear_nonexistent_user_returns_false(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    assert manager.clear_history("unknown_user") is False


def test_disabled_history(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db"),
        history_enabled=False
    )

    assert manager.add_message(
        "user_1", "user", "ذخیره نشود"
    ) is False

    assert manager.get_history("user_1") == []


@pytest.mark.parametrize("role", [
    "system",
    "developer",
    "invalid",
    "",
    None,
    123,
])
def test_invalid_role(tmp_path, role):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    with pytest.raises(ValueError):
        manager.add_message("user_1", role, "پیام")


@pytest.mark.parametrize("content", [
    "",
    "   ",
    None,
    123,
    [],
])
def test_invalid_message_content(tmp_path, content):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    with pytest.raises(ValueError):
        manager.add_message("user_1", "user", content)


@pytest.mark.parametrize("user_id", [
    "",
    "   ",
    None,
    123,
])
def test_invalid_user_id_on_add(tmp_path, user_id):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    with pytest.raises(ValueError):
        manager.add_message(user_id, "user", "پیام")


@pytest.mark.parametrize("max_messages", [
    0,
    -1,
    1.5,
    True,
    None,
    "10",
])
def test_invalid_max_messages(tmp_path, max_messages):
    with pytest.raises(ValueError):
        ConversationManager(
            db_path=str(tmp_path / "test.db"),
            max_messages=max_messages
        )


@pytest.mark.parametrize("enabled", [
    1,
    0,
    "true",
    None,
])
def test_invalid_history_enabled(tmp_path, enabled):
    with pytest.raises(TypeError):
        ConversationManager(
            db_path=str(tmp_path / "test.db"),
            history_enabled=enabled
        )


def test_add_exchange(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    assert manager.add_exchange(
        "user_1",
        "سلام",
        "سلام! چطور می‌توانم کمک کنم؟"
    ) is True

    history = manager.get_history("user_1")

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"


def test_add_exchange_is_atomic(tmp_path, monkeypatch):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    def force_failure(connection, user_id):
        raise RuntimeError("Simulated database operation failure")

    monkeypatch.setattr(
        manager,
        "_enforce_message_limit",
        force_failure
    )

    with pytest.raises(RuntimeError):
        manager.add_exchange(
            "user_1",
            "سلام",
            "سلام!"
        )

    assert manager.get_history("user_1") == []


def test_clear_all(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    manager.add_message("user_1", "user", "پیام اول")
    manager.add_message("user_2", "user", "پیام دوم")

    manager.clear_all()

    assert manager.get_history("user_1") == []
    assert manager.get_history("user_2") == []


def test_get_history_with_invalid_user_id(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    assert manager.get_history("") == []
    assert manager.get_history(None) == []
    assert manager.get_history(123) == []


def test_set_history_enabled_validation(tmp_path):
    manager = ConversationManager(
        db_path=str(tmp_path / "test.db")
    )

    with pytest.raises(TypeError):
        manager.set_history_enabled("yes")

    manager.set_history_enabled(False)
    assert manager.get_history("user_1") == []

    manager.set_history_enabled(True)
    assert manager.add_message(
        "user_1", "user", "فعال شد"
    ) is True
