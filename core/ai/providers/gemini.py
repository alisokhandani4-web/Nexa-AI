
from typing import Optional

import httpx2 as httpx
from google import genai
from google.genai import types
from google.genai.errors import APIError

from ..provider_base import (
    AIProvider,
    ProviderConnectionError,
    ProviderTimeoutError,
    ProviderResponseError,
)


class GeminiProvider(AIProvider):
    """Google Gemini provider for Nexa AI."""

    def __init__(
        self,
        api_key: str,
        model_id: str,
        timeout: int = 30,
        client=None,
    ):
        super().__init__(
            api_key=api_key,
            model_id=model_id,
            timeout=timeout,
        )

        if not isinstance(model_id, str) or not model_id.strip():
            raise ValueError("Model ID cannot be empty.")

        self.client = client or genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=timeout * 1000
            ),
        )

    def get_provider_name(self) -> str:
        return "GeminiProvider"

    def is_configured(self) -> bool:
        return bool(
            isinstance(self.api_key, str)
            and self.api_key.strip()
            and isinstance(self.model_id, str)
            and self.model_id.strip()
        )

    def build_contents(
        self,
        message: str,
        conversation_history: Optional[list] = None,
    ) -> list:
        contents = []

        if isinstance(conversation_history, list):
            for item in conversation_history:
                if not isinstance(item, dict):
                    continue

                role = item.get("role")
                content = item.get("content")

                if role not in ("user", "assistant"):
                    continue

                if not isinstance(content, str) or not content.strip():
                    continue

                contents.append(
                    types.Content(
                        role="model" if role == "assistant" else "user",
                        parts=[types.Part.from_text(text=content)],
                    )
                )

        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=message)],
            )
        )

        return contents

    @staticmethod
    def _raise_provider_error(error: Exception):
        if isinstance(error, (httpx.TimeoutException, TimeoutError)):
            raise ProviderTimeoutError(
                "Gemini request timed out."
            ) from error

        if isinstance(error, httpx.RequestError):
            raise ProviderConnectionError(
                "Could not connect to Gemini."
            ) from error

        if isinstance(error, APIError):
            status_code = getattr(error, "code", None)

            if status_code == 408:
                raise ProviderTimeoutError(
                    "Gemini request timed out."
                ) from error

            if status_code == 429:
                raise ProviderResponseError(
                    "Gemini request limit exceeded."
                ) from error

            if isinstance(status_code, int) and status_code >= 500:
                raise ProviderConnectionError(
                    "Gemini service is temporarily unavailable."
                ) from error

            raise ProviderResponseError(
                f"Gemini API returned an error: "
                f"{status_code or 'unknown'}."
            ) from error

        raise ProviderConnectionError(
            "Could not connect to Gemini."
        ) from error

    def generate_response(
        self,
        message: str,
        conversation_history: Optional[list] = None,
    ) -> str:

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty.")

        if not self.is_configured():
            raise ProviderConnectionError(
                "Gemini provider is not configured."
            )

        contents = self.build_contents(
            message.strip(),
            conversation_history,
        )

        try:
            response = self.client.models.generate_content(
                model=self.model_id,
                contents=contents,
            )

            content = getattr(response, "text", None)

        except (ProviderConnectionError, ProviderTimeoutError,
                ProviderResponseError):
            raise

        except Exception as error:
            self._raise_provider_error(error)

        if not isinstance(content, str) or not content.strip():
            raise ProviderResponseError(
                "Gemini returned empty or invalid content."
            )

        return content.strip()

    def validate_connection(self) -> bool:
        """
        Sends a real request and may consume API quota.
        Do not call without explicit approval.
        """
        if not self.is_configured():
            return False

        self.generate_response("Reply with OK.")
        return True

    def close(self):
        close_method = getattr(self.client, "close", None)

        if callable(close_method):
            close_method()
