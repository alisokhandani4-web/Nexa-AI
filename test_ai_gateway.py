
from core.ai.mock_provider import MockProvider
from core.ai.provider_manager import ProviderManager
from core.ai.engine import AIEngine
from core.ai.conversation import ConversationManager
from core.gateway import NexaGateway


def run_test():
    print("=" * 45)
    print("NEXA AI - GATEWAY INTEGRATION TEST")
    print("=" * 45)

    # 1. Create test conversation manager
    conversation_manager = ConversationManager(
        db_path="data/test_gateway.db",
        history_enabled=True
    )

    conversation_manager.clear_all()

    # 2. Register MockProvider
    provider_manager = ProviderManager()
    mock_provider = MockProvider()

    provider_manager.register_provider(mock_provider)
    provider_manager.set_active_provider("MockProvider")

    # 3. Create AIEngine
    ai_engine = AIEngine(
        provider_manager=provider_manager,
        conversation_manager=conversation_manager
    )

    # 4. Create Gateway
    gateway = NexaGateway(
        research_service=None,
        ai_engine=ai_engine
    )

    # 5. Send first message
    response1 = gateway.handle_message(
        chat_id="test_user",
        message="سلام Nexa"
    )

    print("\nFirst response:")
    print(response1)

    # 6. Send second message
    response2 = gateway.handle_message(
        chat_id="test_user",
        message="حالت چطوره؟"
    )

    print("\nSecond response:")
    print(response2)

    # 7. Check stored history
    history = conversation_manager.get_history("test_user")

    print("\nStored messages:", len(history))

    # 8. Validate results
    passed = (
        "پیام دریافت‌شده: سلام Nexa" in response1
        and "پیام دریافت‌شده: حالت چطوره؟" in response2
        and len(history) == 4
    )

    print("\n" + "=" * 45)
    print("Gateway Integration:", "PASS" if passed else "FAIL")
    print("=" * 45)


if __name__ == "__main__":
    run_test()
