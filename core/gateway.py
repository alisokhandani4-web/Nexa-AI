
import logging

from typing import Optional, Callable

from .ai.provider_manager import ProviderManager


logger = logging.getLogger(__name__)


class NexaGateway:
    """Central request router for Nexa AI."""

    ADMIN_REQUIRED_MESSAGE = (
        "دسترسی غیرمجاز است. این دستور فقط برای مدیر Nexa AI فعال است."
    )

    def __init__(
        self,
        research_service=None,
        ai_engine=None,
        provider_manager: Optional[ProviderManager] = None,
        admin_authorizer: Optional[Callable[[str], bool]] = None
    ):
        self.research_service = research_service
        self.ai_engine = ai_engine
        self.provider_manager = provider_manager
        self.admin_authorizer = admin_authorizer

    def _is_admin(self, user_id):
        """Fail-closed administrator authorization."""

        if user_id is None or self.admin_authorizer is None:
            return False

        if isinstance(user_id, bool):
            return False

        if not isinstance(user_id, (str, int)):
            return False

        normalized_id = str(user_id).strip()

        if not normalized_id:
            return False

        try:
            return self.admin_authorizer(normalized_id) is True

        except Exception:
            logger.exception("Administrator authorization failed.")
            return False

    def handle_message(self, chat_id, message, user_id=None):

        if not isinstance(message, str) or not message.strip():
            return "پیام ورودی معتبر نیست."

        if chat_id is None:
            return "شناسه گفت‌وگو معتبر نیست."

        message = message.strip()

        effective_user_id = (
            user_id if user_id is not None else chat_id
        )

        if message == "/help":
            return self.get_help_message()

        if message == "/report":
            return self.handle_report(
                chat_id,
                user_id=effective_user_id
            )

        if message == "/research" or message.startswith("/research "):
            return self.handle_research(
                chat_id,
                message,
                user_id=effective_user_id
            )

        if message == "/provider":
            return self.handle_provider_status(user_id)

        if message == "/provider list":
            return self.handle_provider_list(user_id)

        if message.startswith("/provider use "):
            return self.handle_provider_use(
                message[len("/provider use "):].strip(),
                user_id
            )

        if message.startswith("/"):
            return (
                "دستور واردشده معتبر نیست.\n"
                "برای مشاهده راهنما، /help را ارسال کنید."
            )

        return self.handle_general_ai(
            chat_id,
            message,
            user_id=effective_user_id
        )

    def handle_provider_status(self, user_id=None):

        if not self._is_admin(user_id):
            return self.ADMIN_REQUIRED_MESSAGE

        if self.provider_manager is None:
            return "مدیریت Provider در دسترس نیست."

        try:
            provider = self.provider_manager.get_active_provider()

            if provider is None:
                return "هیچ Provider فعالی تنظیم نشده است."

            return (
                f"Provider فعال: {provider.get_provider_name()}\n"
                f"شناسه مدل: {provider.get_model_id() or 'نامشخص'}\n"
                f"وضعیت پیکربندی: "
                f"{'آماده' if provider.is_configured() else 'تنظیم‌نشده'}"
            )

        except Exception:
            logger.exception("Could not retrieve provider status.")
            return "دریافت وضعیت Provider با خطا مواجه شد."

    def handle_provider_list(self, user_id=None):

        if not self._is_admin(user_id):
            return self.ADMIN_REQUIRED_MESSAGE

        if self.provider_manager is None:
            return "مدیریت Provider در دسترس نیست."

        try:
            providers = self.provider_manager.list_providers()

            if not providers:
                return "هیچ Provider ثبت‌شده‌ای وجود ندارد."

            active = self.provider_manager.get_active_provider()

            lines = ["فهرست Providerها:"]

            for name in providers:
                provider = self.provider_manager.get_provider(name)
                marker = " [ACTIVE]" if provider is active else ""
                lines.append(f"- {name}{marker}")

            return "\n".join(lines)

        except Exception:
            logger.exception("Could not list providers.")
            return "دریافت فهرست Providerها با خطا مواجه شد."

    def handle_provider_use(self, name, user_id=None):

        if not self._is_admin(user_id):
            return self.ADMIN_REQUIRED_MESSAGE

        if self.provider_manager is None:
            return "مدیریت Provider در دسترس نیست."

        if not isinstance(name, str) or not name.strip():
            return "نام Provider را وارد کنید."

        name = name.strip()

        try:
            if not self.provider_manager.set_active_provider(name):
                return f"Provider با نام {name} پیدا نشد."

            return f"Provider فعال با موفقیت تغییر کرد: {name}"

        except Exception:
            logger.exception("Could not change active provider.")
            return "تغییر Provider با خطا مواجه شد."

    def handle_research(self, chat_id, message, user_id=None):

        session_id = user_id if user_id is not None else chat_id

        query = message[len("/research"):].strip()

        if not query:
            return (
                "لطفاً موضوع پژوهش را وارد کنید.\n"
                "مثال:\n"
                "/research Artificial Intelligence"
            )

        if self.research_service is None:
            return "موتور پژوهش در دسترس نیست."

        try:
            result = self.research_service.search(
                session_id,
                query
            )

            if not isinstance(result, dict):
                return "پاسخ موتور پژوهش معتبر نیست."

            if not result.get("success"):
                return result.get(
                    "message",
                    "جست‌وجوی پژوهشی ناموفق بود."
                )

            return self.research_service.format_results(
                result["query"],
                result["hits"]
            )

        except Exception:
            logger.exception("Research request failed.")
            return "در اجرای درخواست پژوهشی خطایی رخ داد."

    def handle_report(self, chat_id, user_id=None):

        session_id = user_id if user_id is not None else chat_id

        if self.research_service is None:
            return "موتور پژوهش در دسترس نیست."

        try:
            result = self.research_service.create_report(
                session_id
            )

            if not isinstance(result, tuple) or len(result) != 2:
                return "پاسخ سرویس گزارش معتبر نیست."

            success, report_message = result

            if not isinstance(success, bool):
                return "وضعیت ساخت گزارش معتبر نیست."

            if not isinstance(report_message, str):
                return "پاسخ سرویس گزارش معتبر نیست."

            return report_message

        except Exception:
            logger.exception("Report creation failed.")
            return "هنگام ساخت گزارش خطایی رخ داد."

    def handle_general_ai(self, chat_id, message, user_id=None):

        if self.ai_engine is None:
            return (
                "موتور هوش مصنوعی عمومی هنوز آماده استفاده نیست.\n"
                "بخش پژوهش Nexa AI همچنان در دسترس است."
            )

        if user_id is None:
            return "شناسه کاربر معتبر نیست."

        try:
            return self.ai_engine.generate_response(
                message=message,
                user_id=str(user_id)
            )

        except Exception:
            logger.exception("General AI request failed.")
            return "در پردازش پیام توسط هوش مصنوعی خطایی رخ داد."

    @staticmethod
    def get_help_message():
        return (
            "راهنمای Nexa AI\n\n"
            "/research موضوع - جست‌وجوی پژوهشی\n"
            "/report - دریافت گزارش پژوهش\n"
            "/provider - وضعیت Provider (مدیر)\n"
            "/provider list - فهرست Providerها (مدیر)\n"
            "/provider use NAME - تغییر Provider (مدیر)\n"
            "/help - نمایش راهنما\n\n"
            "برای گفت‌وگوی عمومی، پیام خود را ارسال کنید."
        )
