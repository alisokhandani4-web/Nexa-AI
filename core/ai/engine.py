
import logging

from typing import Optional

from .provider_manager import ProviderManager
from .conversation import ConversationManager


logger = logging.getLogger(__name__)


class AIEngine:
    """
    Main orchestration engine for Nexa AI.
    """

    def __init__(
        self,
        provider_manager: ProviderManager,
        conversation_manager: Optional[ConversationManager] = None
    ):
        self.provider_manager = provider_manager
        self.conversation_manager = conversation_manager

    def generate_response(
        self,
        message: str,
        conversation_history: Optional[list] = None,
        user_id: Optional[str] = None
    ) -> str:
        """
        Generate an AI response using the active provider.

        Conversation history is isolated per user.
        Successful exchanges are saved atomically.
        """

        # ======================================
        # INPUT VALIDATION
        # ======================================

        if not isinstance(message, str) or not message.strip():
            return "پیام ورودی معتبر نیست."

        message = message.strip()

        manager = self.conversation_manager

        normalized_user_id = None

        if manager is not None and user_id is not None:

            if (
                not isinstance(user_id, str)
                or not user_id.strip()
            ):
                return "شناسه کاربر معتبر نیست."

            normalized_user_id = user_id.strip()

        # ======================================
        # PROVIDER SELECTION
        # ======================================

        provider = self.provider_manager.get_active_provider()

        if provider is None:
            return (
                "موتور هوش مصنوعی عمومی هنوز پیکربندی نشده است. "
                "لطفاً ابتدا یک ارائه‌دهنده معتبر تنظیم کنید."
            )

        try:

            if not provider.is_configured():
                return "ارائه‌دهنده هوش مصنوعی هنوز پیکربندی نشده است."

        except Exception:

            logger.exception(
                "AI provider configuration check failed."
            )

            return "در بررسی تنظیمات موتور هوش مصنوعی خطایی رخ داد."

        # ======================================
        # CONVERSATION HISTORY
        # ======================================

        if manager is not None and normalized_user_id is not None:

            try:

                history = manager.get_history(
                    normalized_user_id
                )

            except Exception:

                logger.exception(
                    "Could not load conversation history."
                )

                # Do not use another user's or external
                # conversation history as a fallback.
                history = []

        else:

            history = (
                conversation_history
                if isinstance(conversation_history, list)
                else []
            )

        # ======================================
        # GENERATE RESPONSE
        # ======================================

        try:

            response = provider.generate_response(
                message=message,
                conversation_history=history
            )

        except Exception:

            logger.exception(
                "AI provider response generation failed."
            )

            return "در ارتباط با موتور هوش مصنوعی خطایی رخ داد."

        # ======================================
        # RESPONSE VALIDATION
        # ======================================

        if not isinstance(response, str) or not response.strip():

            logger.warning(
                "AI provider returned an invalid response."
            )

            return "ارائه‌دهنده پاسخ معتبری برنگرداند."

        response = response.strip()

        # ======================================
        # ATOMIC CONVERSATION STORAGE
        # ======================================

        if manager is not None and normalized_user_id is not None:

            try:

                manager.add_exchange(
                    user_id=normalized_user_id,
                    user_message=message,
                    assistant_message=response
                )

            except Exception:

                logger.exception(
                    "Could not save conversation exchange."
                )

                # The generated response is still returned.
                # A failed database transaction must not
                # discard a successful AI response.

        # ======================================
        # FINAL RESPONSE
        # ======================================

        return response
