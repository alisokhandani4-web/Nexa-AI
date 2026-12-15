
from typing import Optional

from .provider_base import AIProvider


class MockProvider(AIProvider):
    """A local test provider for Nexa AI."""

    def __init__(self):
        super().__init__(api_key="LOCAL_TEST")

    def generate_response(
        self,
        message: str,
        conversation_history: Optional[list] = None
    ) -> str:

        if not isinstance(message, str) or not message.strip():
            return "پیام معتبر نیست."

        return (
            "پاسخ آزمایشی Nexa AI\n\n"
            f"پیام دریافت‌شده: {message.strip()}\n\n"
            "وضعیت: MockProvider فعال است.\n"
            "این پاسخ توسط مدل هوش مصنوعی واقعی تولید نشده است."
        )

    def validate_connection(self) -> bool:
        return True

    def get_provider_name(self) -> str:
        return "MockProvider"
