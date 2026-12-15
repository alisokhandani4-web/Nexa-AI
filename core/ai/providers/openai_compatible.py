
import requests

from typing import Optional

from ..provider_base import (
    AIProvider,
    ProviderConnectionError,
    ProviderTimeoutError,
    ProviderResponseError
)


class OpenAICompatibleProvider(AIProvider):
    """
    Generic provider for APIs compatible with
    the OpenAI Chat Completions format.
    """

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model_id: str,
        timeout: int = 30
    ):
        super().__init__(
            api_key=api_key,
            model_id=model_id,
            timeout=timeout
        )

        if not isinstance(base_url, str) or not base_url.strip():
            raise ValueError("Base URL cannot be empty.")

        self.base_url = base_url.strip().rstrip("/")
        self.endpoint = f"{self.base_url}/chat/completions"

        self.session = requests.Session()

    def get_provider_name(self) -> str:
        return "OpenAICompatibleProvider"

    def is_configured(self) -> bool:
        return bool(
            self.api_key
            and self.api_key.strip()
            and self.base_url
            and self.model_id
        )

    def get_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def build_messages(
        self,
        message: str,
        conversation_history: Optional[list] = None
    ) -> list:

        messages = []

        if conversation_history:
            for item in conversation_history:
                if not isinstance(item, dict):
                    continue

                role = item.get("role")
                content = item.get("content")

                if role not in ("user", "assistant"):
                    continue

                if not isinstance(content, str) or not content.strip():
                    continue

                messages.append({
                    "role": role,
                    "content": content
                })

        messages.append({
            "role": "user",
            "content": message
        })

        return messages

    def _send_request(self, payload: dict) -> dict:
        try:
            response = self.session.post(
                self.endpoint,
                headers=self.get_headers(),
                json=payload,
                timeout=self.timeout
            )

        except requests.Timeout as error:
            raise ProviderTimeoutError(
                "AI provider request timed out."
            ) from error

        except requests.RequestException as error:
            raise ProviderConnectionError(
                "Could not connect to AI provider."
            ) from error

        if not response.ok:
            raise ProviderResponseError(
                f"AI provider returned HTTP {response.status_code}."
            )

        try:
            data = response.json()
        except ValueError as error:
            raise ProviderResponseError(
                "AI provider returned invalid JSON."
            ) from error

        if not isinstance(data, dict):
            raise ProviderResponseError(
                "AI provider returned an invalid response structure."
            )

        return data

    def generate_response(
        self,
        message: str,
        conversation_history: Optional[list] = None
    ) -> str:

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        if not self.is_configured():
            raise ProviderConnectionError(
                "AI provider is not configured."
            )

        payload = {
            "model": self.model_id,
            "messages": self.build_messages(
                message.strip(),
                conversation_history
            )
        }

        data = self._send_request(payload)

        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ProviderResponseError(
                "AI provider returned an unexpected response."
            ) from error

        if not isinstance(content, str) or not content.strip():
            raise ProviderResponseError(
                "AI provider returned empty content."
            )

        return content.strip()

    def validate_connection(self) -> bool:
        """
        Check API configuration and connectivity.

        Uses a minimal chat-completion request.
        This method may consume API credits.
        """

        if not self.is_configured():
            return False

        payload = {
            "model": self.model_id,
            "messages": [
                {
                    "role": "user",
                    "content": "Reply with OK."
                }
            ],
            "max_tokens": 5
        }

        self._send_request(payload)
        return True

    def close(self):
        self.session.close()
