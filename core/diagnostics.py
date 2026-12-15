
import json
import os
import sqlite3
import sys

from pathlib import Path
from importlib.util import find_spec


class NexaDiagnostics:
    """Offline health and security diagnostics for Nexa AI."""

    VERSION = "3.1"

    FORBIDDEN_SECRET_KEYS = {
        "api_key",
        "apikey",
        "token",
        "access_token",
        "secret",
        "client_secret",
        "password",
        "authorization",
        "credentials",
    }

    REQUIRED_FILES = [
        "main.py",
        "requirements.txt",
        "core/__init__.py",
        "core/config.py",
        "core/diagnostics.py",
        "core/ai/__init__.py",
        "core/ai/engine.py",
        "core/ai/provider_base.py",
        "core/ai/provider_manager.py",
        "core/ai/provider_loader.py",
        "core/ai/conversation.py",
        "core/ai/providers/openai_compatible.py",
        "core/ai/providers/gemini.py",
    ]

    REQUIRED_DIRECTORIES = [
        "core",
        "core/ai",
        "core/ai/providers",
        "data",
        "logs",
        "reports",
    ]

    DEPENDENCIES = [
        "requests",
        "dotenv",
        "google.genai",
        "httpx2",
    ]

    def __init__(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.results = []

    # ======================================
    # RESULT MANAGEMENT
    # ======================================

    def check(self, name, condition, details=""):
        self.results.append({
            "name": name,
            "status": "PASS" if condition else "FAIL",
            "details": str(details),
        })

    def warn(self, name, details):
        self.results.append({
            "name": name,
            "status": "WARN",
            "details": str(details),
        })

    # ======================================
    # PYTHON ENVIRONMENT
    # ======================================

    def check_python(self):
        version = sys.version_info

        self.check(
            "Python version",
            version >= (3, 10),
            sys.version.split()[0],
        )

    def check_dependencies(self):
        for package in self.DEPENDENCIES:
            try:
                available = find_spec(package) is not None
            except (ImportError, ValueError, ModuleNotFoundError):
                available = False

            self.check(
                f"Dependency: {package}",
                available,
                "Available" if available else "Not installed",
            )

    # ======================================
    # PROJECT STRUCTURE
    # ======================================

    def check_files(self):
        for filename in self.REQUIRED_FILES:
            exists = (self.project_root / filename).is_file()

            self.check(
                f"File: {filename}",
                exists,
                "Found" if exists else "Missing",
            )

        env_file = self.project_root / ".env"

        if env_file.is_file():
            self.check(
                "Environment file",
                True,
                "Found",
            )
        else:
            self.warn(
                "Environment file",
                "Not found; system environment variables may be used",
            )

    def check_directories(self):
        for folder in self.REQUIRED_DIRECTORIES:
            exists = (self.project_root / folder).is_dir()

            self.check(
                f"Directory: {folder}",
                exists,
                "Found" if exists else "Missing",
            )

    # ======================================
    # CONFIGURATION SECURITY
    # ======================================

    @staticmethod
    def normalize_key(key):
        if not isinstance(key, str):
            return ""

        return key.strip().lower().replace("-", "_")

    def contains_forbidden_secret(self, data):
        if isinstance(data, dict):
            for key, value in data.items():
                if self.normalize_key(key) in self.FORBIDDEN_SECRET_KEYS:
                    return True

                if self.contains_forbidden_secret(value):
                    return True

        elif isinstance(data, list):
            for value in data:
                if self.contains_forbidden_secret(value):
                    return True

        return False

    def load_config(self):
        config_file = self.project_root / "data" / "config.json"

        if not config_file.is_file():
            raise FileNotFoundError("Configuration file missing")

        with config_file.open("r", encoding="utf-8") as file:
            config = json.load(file)

        if not isinstance(config, dict):
            raise ValueError("Root configuration must be a dictionary")

        return config

    def check_config(self):
        try:
            config = self.load_config()

            self.check(
                "Configuration JSON",
                True,
                "Valid JSON structure",
            )

            ai_settings = config.get("ai_provider", {})
            valid_ai_settings = isinstance(ai_settings, dict)

            providers = (
                ai_settings.get("providers", {})
                if valid_ai_settings else None
            )

            valid_providers = isinstance(providers, dict)

            self.check(
                "Provider configuration structure",
                valid_ai_settings and valid_providers,
                "Valid" if valid_ai_settings and valid_providers
                else "Invalid provider configuration",
            )

            secure = not self.contains_forbidden_secret(config)

            self.check(
                "Configuration secret protection",
                secure,
                "No forbidden secret keys found"
                if secure else "Forbidden secret key detected",
            )

        except FileNotFoundError:
            self.check(
                "Configuration JSON",
                False,
                "Configuration file missing",
            )

        except (OSError, json.JSONDecodeError, UnicodeError, ValueError):
            self.check(
                "Configuration JSON",
                False,
                "Could not read or validate configuration",
            )

    # ======================================
    # ENVIRONMENT VARIABLES
    # ======================================

    def read_env_values(self):
        """
        Read environment variables without displaying their values.

        Existing system environment variables take precedence over .env.
        Returns (values, error).
        """

        values = dict(os.environ)
        env_file = self.project_root / ".env"

        if not env_file.is_file():
            return values, None

        try:
            for line in env_file.read_text(
                encoding="utf-8"
            ).splitlines():

                line = line.strip()

                if not line or line.startswith("#") or "=" not in line:
                    continue

                key, value = line.split("=", 1)

                key = key.strip()
                value = value.strip().strip("\"'")

                if key and key not in values:
                    values[key] = value

            return values, None

        except (OSError, UnicodeError) as error:
            return values, type(error).__name__

    # ======================================
    # PROVIDER ENVIRONMENT
    # ======================================

    def check_provider_environment(self):
        try:
            config = self.load_config()
            settings = config.get("ai_provider", {})

            if not isinstance(settings, dict):
                self.check(
                    "Provider environment",
                    False,
                    "Invalid AI provider settings",
                )
                return

            providers = settings.get("providers", {})

            if not isinstance(providers, dict):
                self.check(
                    "Provider environment",
                    False,
                    "Invalid provider collection",
                )
                return

            if not providers:
                self.check(
                    "Provider environment",
                    True,
                    "No external providers configured",
                )
                return

            environment, env_error = self.read_env_values()

            if env_error:
                self.check(
                    "Environment file readability",
                    False,
                    f"Could not read environment file: {env_error}",
                )
                return

            for name, provider in providers.items():
                result_name = f"Provider environment: {name}"

                if not isinstance(provider, dict):
                    self.check(
                        result_name,
                        False,
                        "Invalid provider configuration",
                    )
                    continue

                env_name = provider.get("api_key_env")

                if not isinstance(env_name, str) or not env_name.strip():
                    self.check(
                        result_name,
                        False,
                        "Missing or invalid api_key_env setting",
                    )
                    continue

                env_name = env_name.strip()
                credential = environment.get(env_name, "")

                if isinstance(credential, str) and credential.strip():
                    self.check(
                        result_name,
                        True,
                        "Credential variable available",
                    )
                else:
                    self.warn(
                        result_name,
                        "Credential not configured; live connection unavailable",
                    )

        except FileNotFoundError:
            self.check(
                "Provider environment",
                False,
                "Configuration unavailable",
            )

        except (OSError, ValueError, TypeError, AttributeError):
            self.check(
                "Provider environment",
                False,
                "Could not inspect provider settings",
            )

    # ======================================
    # DATABASE
    # ======================================

    def check_database(self):
        database = self.project_root / "data" / "nexa.db"

        if not database.is_file():
            self.check(
                "SQLite database",
                False,
                "Database file missing",
            )
            return

        connection = None

        try:
            connection = sqlite3.connect(
                f"{database.as_uri()}?mode=ro",
                uri=True,
                timeout=5,
            )

            result = connection.execute(
                "PRAGMA quick_check"
            ).fetchone()

            healthy = result is not None and result[0] == "ok"

            self.check(
                "SQLite integrity",
                healthy,
                "Database integrity OK"
                if healthy else "Integrity check failed",
            )

            tables = {
                row[0]
                for row in connection.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    """
                ).fetchall()
            }

            table_exists = "ai_messages" in tables

            self.check(
                "AI conversation table",
                table_exists,
                "Found" if table_exists else "Table missing",
            )

            if table_exists:
                columns = {
                    row[1]
                    for row in connection.execute(
                        "PRAGMA table_info(ai_messages)"
                    ).fetchall()
                }

                self.check(
                    "AI conversation table structure",
                    bool(columns),
                    "Table has columns"
                    if columns else "Table has no columns",
                )

        except sqlite3.Error as error:
            self.check(
                "SQLite database",
                False,
                type(error).__name__,
            )

        finally:
            if connection is not None:
                connection.close()

    # ======================================
    # RESEARCH ENGINE
    # ======================================

    def check_research_engine(self):
        required = [
            "core/bale_research.py",
            "core/research_quality.py",
        ]

        for filename in required:
            exists = (self.project_root / filename).is_file()

            self.check(
                f"Research component: {filename}",
                exists,
                "Found" if exists else "Missing",
            )

    # ======================================
    # LOGGING
    # ======================================

    def check_logging_directory(self):
        logs = self.project_root / "logs"

        exists = logs.is_dir()
        writable = exists and os.access(logs, os.W_OK)

        self.check(
            "Logging directory",
            writable,
            "Directory available"
            if writable else "Directory missing or not writable",
        )

    # ======================================
    # HEALTH SCORE
    # ======================================

    def calculate_health_score(self):
        if not self.results:
            return 0

        # PASS = 1 point, WARN = 0.5 point, FAIL = 0 points.
        score = 0

        for result in self.results:
            if result["status"] == "PASS":
                score += 1
            elif result["status"] == "WARN":
                score += 0.5

        return round((score / len(self.results)) * 100, 2)

    # ======================================
    # RUN DIAGNOSTICS
    # ======================================

    def run(self):
        self.results = []

        print(
            f"\n========== NEXA AI DIAGNOSTICS {self.VERSION} =========="
        )

        self.check_python()
        self.check_dependencies()
        self.check_files()
        self.check_directories()
        self.check_config()
        self.check_provider_environment()
        self.check_database()
        self.check_research_engine()
        self.check_logging_directory()

        passed = 0
        warned = 0
        failed = 0

        for result in self.results:
            print(
                f"[{result['status']}] "
                f"{result['name']}: "
                f"{result['details']}"
            )

            if result["status"] == "PASS":
                passed += 1
            elif result["status"] == "WARN":
                warned += 1
            else:
                failed += 1

        total = len(self.results)
        percentage = self.calculate_health_score()

        print("\n--------------- SUMMARY ----------------")
        print(f"Passed: {passed}")
        print(f"Warnings: {warned}")
        print(f"Failed: {failed}")
        print(f"Total:  {total}")
        print(f"Health score: {percentage}%")
        print("=========================================")

        return failed == 0


if __name__ == "__main__":
    diagnostics = NexaDiagnostics()
    diagnostics.run()
