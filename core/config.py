
import json
from copy import deepcopy
from pathlib import Path


class ConfigManager:
    """Manage Nexa AI application settings safely."""

    FORBIDDEN_SECRET_KEYS = {
        "api_key",
        "apikey",
        "token",
        "access_token",
        "secret",
        "client_secret",
        "password",
        "authorization",
        "credentials"
    }

    def __init__(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.config_dir = self.project_root / "data"
        self.config_file = self.config_dir / "config.json"

        self.default_config = {
            "app_name": "Nexa AI",
            "version": "1.0.0",
            "language": "fa",
            "max_search_results": 5,
            "reports_directory": "reports",
            "history_enabled": True,
            "auto_save_reports": True,
            "ai_history_enabled": False,
            "ai_provider": {
                "active_provider": None,
                "providers": {}
            }
        }

        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config = self.load()

    @staticmethod
    def _normalize_key(key):
        if not isinstance(key, str):
            return ""

        return key.strip().lower().replace("-", "_")

    def _check_for_secrets(self, data, path="root"):
        """Reject secret values at every nesting level."""

        if isinstance(data, dict):
            for key, value in data.items():
                normalized_key = self._normalize_key(key)

                if normalized_key in self.FORBIDDEN_SECRET_KEYS:
                    raise ValueError(
                        f"Secret configuration key is forbidden: {path}.{key}"
                    )

                self._check_for_secrets(
                    value,
                    f"{path}.{key}"
                )

        elif isinstance(data, list):
            for index, value in enumerate(data):
                self._check_for_secrets(
                    value,
                    f"{path}[{index}]"
                )

    def _normalize_provider_settings(self, settings):
        """Validate and normalize AI provider settings."""

        defaults = deepcopy(self.default_config["ai_provider"])

        if not isinstance(settings, dict):
            raise ValueError("AI provider settings must be a dictionary.")

        normalized = defaults
        normalized.update(deepcopy(settings))

        active = normalized.get("active_provider")

        if active is not None:
            if not isinstance(active, str):
                raise ValueError("Active provider must be a string or None.")

            active = active.strip()
            normalized["active_provider"] = active or None

        providers = normalized.get("providers")

        if not isinstance(providers, dict):
            raise ValueError("Providers must be a dictionary.")

        self._check_for_secrets(normalized)

        for name, provider_config in providers.items():

            if not isinstance(name, str) or not name.strip():
                raise ValueError("Invalid provider name.")

            if not isinstance(provider_config, dict):
                raise ValueError(
                    f"Invalid configuration for provider: {name}"
                )

        return normalized

    def _normalize_full_config(self, config):
        """Validate the complete application configuration."""

        if not isinstance(config, dict):
            raise TypeError("Configuration must be a dictionary.")

        normalized = deepcopy(self.default_config)
        normalized.update(deepcopy(config))

        normalized["ai_provider"] = (
            self._normalize_provider_settings(
                normalized.get("ai_provider", {})
            )
        )

        return normalized

    def load(self):
        """Load settings or create default settings."""

        if not self.config_file.exists():
            default = deepcopy(self.default_config)
            self.save(default)
            return default

        try:
            with open(
                self.config_file,
                "r",
                encoding="utf-8"
            ) as file:
                saved_config = json.load(file)

            return self._normalize_full_config(saved_config)

        except (json.JSONDecodeError, OSError, ValueError, TypeError):
            print("[WARNING] Config file could not be loaded.")
            return deepcopy(self.default_config)

    def save(self, config=None):
        """Validate and save settings to JSON."""

        if config is not None:
            self.config = self._normalize_full_config(config)
        else:
            self.config = self._normalize_full_config(self.config)

        self.config_dir.mkdir(parents=True, exist_ok=True)

        with open(
            self.config_file,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                self.config,
                file,
                ensure_ascii=False,
                indent=4
            )

    def get(self, key, default=None):
        """Get a setting."""

        return self.config.get(key, default)

    def set(self, key, value):
        """Update and save a setting."""

        if not isinstance(key, str) or not key.strip():
            raise ValueError("Setting key must be a non-empty string.")

        updated = deepcopy(self.config)
        updated[key] = value

        self.save(updated)

    def get_ai_provider_settings(self):
        """Return a safe copy of provider settings."""

        return deepcopy(self.config["ai_provider"])

    def set_ai_provider_settings(self, settings):
        """Update provider settings."""

        normalized = self._normalize_provider_settings(settings)

        updated = deepcopy(self.config)
        updated["ai_provider"] = normalized

        self.save(updated)

    def reset(self):
        """Restore default settings."""

        self.save(deepcopy(self.default_config))

    def show(self):
        """Display current settings."""

        print("\n========== NEXA AI CONFIG ==========")

        for key, value in self.config.items():
            print(f"{key}: {value}")

        print("====================================")


if __name__ == "__main__":
    settings = ConfigManager()
    settings.show()
