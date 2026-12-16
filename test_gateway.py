
import tempfile
from pathlib import Path

from core.ai.mock_provider import MockProvider
from core.ai.provider_manager import ProviderManager
from core.ai.engine import AIEngine
from core.ai.conversation import ConversationManager
from core.gateway import NexaGateway


class MockResearchService:

    def __init__(self):
        self.last_query = None
        self.last_chat_id = None

    def search(self, chat_id, query):
        self.last_chat_id = chat_id
        self.last_query = query

        return {
            "success": True,
            "query": query,
            "hits": [
                {"title": "Test Research Result"}
            ]
        }

    def format_results(self, query, hits):
        return f"نتایج پژوهش: {query} | تعداد: {len(hits)}"

    def create_report(self, chat_id):
        self.last_chat_id = chat_id
        return True, "گزارش آزمایشی با موفقیت ساخته شد."


def create_gateway(
    db_path,
    research_service=None,
    admin_authorizer=None
):
    conversation_manager = ConversationManager(
        db_path=str(db_path),
        history_enabled=True
    )

    provider_manager = ProviderManager()
    provider_manager.register_provider(MockProvider())
    provider_manager.set_active_provider("MockProvider")

    ai_engine = AIEngine(
        provider_manager=provider_manager,
        conversation_manager=conversation_manager
    )

    gateway = NexaGateway(
        research_service=research_service,
        ai_engine=ai_engine,
        provider_manager=provider_manager,
        admin_authorizer=admin_authorizer
    )

    return gateway, conversation_manager, provider_manager


# --------------------------------------------------
# Existing Gateway tests
# --------------------------------------------------

def test_general_ai_routing():
    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, _ = create_gateway(Path(temp_dir) / "test.db")

        response = gateway.handle_message("user_1", "سلام Nexa")

        assert "پیام دریافت‌شده: سلام Nexa" in response
        assert "MockProvider فعال است" in response


def test_conversation_history():
    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, manager, _ = create_gateway(
            Path(temp_dir) / "test.db"
        )

        gateway.handle_message("user_1", "سلام")
        gateway.handle_message("user_1", "حالت چطوره؟")

        history = manager.get_history("user_1")

        assert len(history) == 4
        assert history[0]["content"] == "سلام"
        assert history[2]["content"] == "حالت چطوره؟"


def test_user_history_isolation():
    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, manager, _ = create_gateway(
            Path(temp_dir) / "test.db"
        )

        gateway.handle_message("user_1", "سلام")
        gateway.handle_message("user_2", "درود")

        history_1 = manager.get_history("user_1")
        history_2 = manager.get_history("user_2")

        assert len(history_1) == 2
        assert len(history_2) == 2
        assert history_1[0]["content"] == "سلام"
        assert history_2[0]["content"] == "درود"


def test_help_command():
    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db"
        )

        response = gateway.handle_message("user_1", "/help")

        assert "راهنمای Nexa AI" in response
        assert "/research" in response
        assert "/report" in response


def test_invalid_command():
    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db"
        )

        response = gateway.handle_message("user_1", "/unknown")

        assert "معتبر نیست" in response


def test_empty_message():
    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db"
        )

        response = gateway.handle_message("user_1", "   ")

        assert "معتبر نیست" in response


def test_research_routing():
    with tempfile.TemporaryDirectory() as temp_dir:
        research = MockResearchService()

        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db",
            research_service=research
        )

        response = gateway.handle_message(
            "user_1",
            "/research Artificial Intelligence"
        )

        assert "نتایج پژوهش" in response
        assert research.last_query == "Artificial Intelligence"
        assert research.last_chat_id == "user_1"


def test_empty_research_query():
    with tempfile.TemporaryDirectory() as temp_dir:
        research = MockResearchService()

        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db",
            research_service=research
        )

        response = gateway.handle_message(
            "user_1",
            "/research"
        )

        assert "موضوع پژوهش" in response


def test_report_routing():
    with tempfile.TemporaryDirectory() as temp_dir:
        research = MockResearchService()

        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db",
            research_service=research
        )

        response = gateway.handle_message("user_1", "/report")

        assert "گزارش آزمایشی" in response
        assert research.last_chat_id == "user_1"


def test_gateway_without_research_service():
    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db"
        )

        response = gateway.handle_message(
            "user_1",
            "/research AI"
        )

        assert "موتور پژوهش در دسترس نیست" in response


# --------------------------------------------------
# New security tests
# --------------------------------------------------

def admin_authorizer(user_id):
    return user_id == "admin-1"


def test_unauthorized_provider_commands():
    """Ordinary users must not access any provider command."""

    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db",
            admin_authorizer=admin_authorizer
        )

        commands = [
            "/provider",
            "/provider list",
            "/provider use MockProvider"
        ]

        for command in commands:
            response = gateway.handle_message(
                "chat_1",
                command,
                user_id="ordinary-user"
            )

            assert response == gateway.ADMIN_REQUIRED_MESSAGE


def test_provider_commands_without_user_id():
    """Missing sender identity must never grant admin access."""

    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db",
            admin_authorizer=admin_authorizer
        )

        commands = [
            "/provider",
            "/provider list",
            "/provider use MockProvider"
        ]

        for command in commands:
            response = gateway.handle_message(
                "chat_1",
                command
            )

            assert response == gateway.ADMIN_REQUIRED_MESSAGE


def test_unauthorized_user_cannot_change_provider():
    """Unauthorized requests must not change the active provider."""

    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, provider_manager = create_gateway(
            Path(temp_dir) / "test.db",
            admin_authorizer=admin_authorizer
        )

        original_provider = provider_manager.get_active_provider()

        response = gateway.handle_message(
            "chat_1",
            "/provider use MockProvider",
            user_id="ordinary-user"
        )

        assert response == gateway.ADMIN_REQUIRED_MESSAGE
        assert provider_manager.get_active_provider() is original_provider


def test_authorized_admin_can_access_provider_commands():
    """Authorized admin can view status, list and select providers."""

    with tempfile.TemporaryDirectory() as temp_dir:
        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db",
            admin_authorizer=admin_authorizer
        )

        status = gateway.handle_message(
            "chat_1",
            "/provider",
            user_id="admin-1"
        )

        provider_list = gateway.handle_message(
            "chat_1",
            "/provider list",
            user_id="admin-1"
        )

        change = gateway.handle_message(
            "chat_1",
            "/provider use MockProvider",
            user_id="admin-1"
        )

        assert "Provider فعال" in status
        assert "MockProvider" in provider_list
        assert "با موفقیت تغییر کرد" in change


def test_admin_authorization_fails_closed():
    """Invalid or failing authorization must deny access."""

    with tempfile.TemporaryDirectory() as temp_dir:

        def failing_authorizer(user_id):
            raise RuntimeError("Authorization failure")

        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db",
            admin_authorizer=failing_authorizer
        )

        response = gateway.handle_message(
            "chat_1",
            "/provider list",
            user_id="admin-1"
        )

        assert response == gateway.ADMIN_REQUIRED_MESSAGE

def test_group_research_report_isolation():
    """Users in the same group must have isolated research sessions."""

    with tempfile.TemporaryDirectory() as temp_dir:
        research = MockResearchService()

        gateway, _, _ = create_gateway(
            Path(temp_dir) / "test.db",
            research_service=research
        )

        # Two users share one group chat.
        gateway.handle_message(
            "group_1",
            "/research موضوع کاربر اول",
            user_id="user_1"
        )

        gateway.handle_message(
            "group_1",
            "/research موضوع کاربر دوم",
            user_id="user_2"
        )

        # Report request from the first user.
        gateway.handle_message(
            "group_1",
            "/report",
            user_id="user_1"
        )

        assert research.last_chat_id == "user_1"

        # Report request from the second user.
        gateway.handle_message(
            "group_1",
            "/report",
            user_id="user_2"
        )

        assert research.last_chat_id == "user_2"











# --------------------------------------------------
# Manual test runner
# --------------------------------------------------

if __name__ == "__main__":

    tests = [
        test_general_ai_routing,
        test_conversation_history,
        test_user_history_isolation,
        test_help_command,
        test_invalid_command,
        test_empty_message,
        test_research_routing,
        test_empty_research_query,
        test_report_routing,
        test_gateway_without_research_service,
        test_unauthorized_provider_commands,
        test_provider_commands_without_user_id,
        test_unauthorized_user_cannot_change_provider,
        test_authorized_admin_can_access_provider_commands,
        test_admin_authorization_fails_closed,
                test_group_research_report_isolation,
]

    print("=" * 50)
    print("NEXA AI - GATEWAY SECURITY TEST")
    print("=" * 50)

    failed = []

    for test in tests:
        try:
            test()
            print(f"[PASS] {test.__name__}")
        except Exception as error:
            failed.append((test.__name__, error))
            print(f"[FAIL] {test.__name__}: {error}")

    print("\n" + "=" * 50)
    print(f"Results: {len(tests) - len(failed)}/{len(tests)} passed")
    print("=" * 50)

    if failed:
        raise SystemExit(1)

    print("All Gateway tests passed.")
