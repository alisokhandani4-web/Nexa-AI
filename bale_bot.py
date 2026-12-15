import os
import time
import logging
import requests

from pathlib import Path
from dotenv import load_dotenv

from core.config import ConfigManager
from core.bale_research import BaleResearchService

from core.ai import (
    AIEngine,
    ProviderManager,
    ConversationManager
)

from core.ai.mock_provider import MockProvider

from core.ai.provider_loader import (
    ProviderLoader,
    ProviderConfigurationError
)

from core.gateway import NexaGateway
from core.bot_resilience import RetryPolicy, UpdateRetryTracker
from core.dead_letter_queue import DeadLetterQueue


# ==========================================
# CONFIGURATION
# ==========================================

PROJECT_DIR = Path(__file__).resolve().parent

load_dotenv(PROJECT_DIR / ".env")

TOKEN = os.getenv("BALE_BOT_TOKEN")

BALE_ADMIN_USER_ID = os.getenv(
    "BALE_ADMIN_USER_ID",
    ""
).strip()

BASE_URL = "https://tapi.bale.ai/bot"
API_URL = f"{BASE_URL}{TOKEN}" if TOKEN else None

POLLING_TIMEOUT = 30
REQUEST_TIMEOUT = (15, 65)
MESSAGE_LIMIT = 3900
RETRY_DELAY = 5


# ==========================================
# LOGGING
# ==========================================

LOG_DIR = PROJECT_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "bale_bot.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("NexaBaleBot")


# ==========================================
# NEXA CORE INITIALIZATION
# ==========================================

config_manager = ConfigManager()
research_service = BaleResearchService()


# ==========================================
# PROVIDER MANAGER
# ==========================================

provider_manager = ProviderManager()

provider_loader = ProviderLoader(
    config_manager=config_manager,
    provider_manager=provider_manager
)

provider_mode = "TEST"


def activate_mock_provider():
    """Activate the local test provider."""

    mock_provider = MockProvider()

    provider_manager.register_provider(mock_provider)
    provider_manager.set_active_provider("MockProvider")


try:
    loaded_providers = provider_loader.load_configured_providers()

    logger.info(
        "Configured providers loaded: %s",
        ", ".join(loaded_providers) if loaded_providers else "None"
    )

    provider_restored = provider_loader.restore_active_provider()

    if provider_restored:
        provider_mode = "CONFIGURED"
        logger.info("Configured AI provider restored successfully.")

    else:
        activate_mock_provider()
        logger.info("MockProvider activated as fallback.")

except ProviderConfigurationError as error:
    logger.warning(
        "Provider configuration unavailable: %s",
        error
    )

    activate_mock_provider()
    logger.warning("MockProvider activated as fallback.")


# ==========================================
# CONVERSATION MANAGER
# ==========================================

conversation_manager = ConversationManager(
    history_enabled=config_manager.get(
        "ai_history_enabled",
        False
    )
)


# ==========================================
# AI ENGINE
# ==========================================

ai_engine = AIEngine(
    provider_manager=provider_manager,
    conversation_manager=conversation_manager
)


# ==========================================
# ADMIN HELPERS
# ==========================================

def is_admin(user_id):
    """Check administrator identity using sender ID."""

    if not BALE_ADMIN_USER_ID or user_id is None:
        return False

    if isinstance(user_id, bool):
        return False

    if not isinstance(user_id, (str, int)):
        return False

    return str(user_id).strip() == BALE_ADMIN_USER_ID


# ==========================================
# NEXA GATEWAY
# ==========================================

gateway = NexaGateway(
    research_service=research_service,
    ai_engine=ai_engine,
    provider_manager=provider_manager,
    admin_authorizer=is_admin
)


# ==========================================
# HTTP SESSION
# ==========================================

session = requests.Session()


# ==========================================
# BOT RESILIENCE
# ==========================================

retry_policy = RetryPolicy(
    initial_delay=2,
    multiplier=2,
    max_delay=30
)

# max_attempts in UpdateRetryTracker means the number of retries
# allowed after the initial failed processing attempt.
update_retry_tracker = UpdateRetryTracker(max_attempts=3)

dead_letter_queue = DeadLetterQueue(
    PROJECT_DIR / "data" / "dead_letters.db"
)


# ==========================================
# MESSAGE HELPERS
# ==========================================

def split_message(message, limit=MESSAGE_LIMIT):
    """Split long messages into safe-sized chunks."""

    message = str(message or "")

    if limit <= 0:
        raise ValueError("Message limit must be positive.")

    if len(message) <= limit:
        return [message]

    chunks = []

    while message:
        if len(message) <= limit:
            chunks.append(message)
            break

        split_at = message.rfind("\n", 0, limit)

        if split_at < limit // 2:
            split_at = limit

        chunks.append(message[:split_at])
        message = message[split_at:].lstrip()

    return chunks


def send_message(chat_id, text):
    """Send a message and report whether all chunks were delivered."""

    if not API_URL:
        logger.error("Bot token is missing.")
        return False

    for chunk in split_message(text):

        try:
            response = session.post(
                f"{API_URL}/sendMessage",
                json={
                    "chat_id": chat_id,
                    "text": chunk
                },
                timeout=REQUEST_TIMEOUT
            )

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                logger.error("Invalid sendMessage response structure.")
                return False

            if data.get("ok") is not True:
                logger.error("Bale sendMessage returned unsuccessful status.")
                return False

        except requests.RequestException as error:
            # Do not log exception details because the URL contains the bot token.
            logger.error(
                "Could not send message to Bale. Error type: %s",
                type(error).__name__
            )
            return False

        except ValueError:
            logger.error("Invalid JSON received from Bale sendMessage.")
            return False

    return True


# ==========================================
# BALE API
# ==========================================

def get_updates(offset=None):
    """Fetch updates and validate the API response."""

    if not API_URL:
        raise RuntimeError("Bot API URL is unavailable.")

    params = {
        "timeout": POLLING_TIMEOUT
    }

    if offset is not None:
        params["offset"] = offset

    response = session.get(
        f"{API_URL}/getUpdates",
        params=params,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise RuntimeError("Invalid Bale API response structure.")

    if data.get("ok") is not True:
        raise RuntimeError(
            "Bale getUpdates returned an unsuccessful response."
        )

    updates = data.get("result")

    if not isinstance(updates, list):
        raise RuntimeError(
            "Bale getUpdates returned an invalid result."
        )

    return updates


# ==========================================
# MESSAGE HANDLER
# ==========================================

def handle_message(message):
    """Process one incoming message.

    Returns:
        True: Message processing and response delivery succeeded.
        False: Processing or response delivery failed.
    """

    global provider_mode

    if not isinstance(message, dict):
        logger.warning("Invalid incoming message structure.")
        return True

    chat = message.get("chat")
    sender = message.get("from")

    if not isinstance(chat, dict):
        logger.warning("Incoming message has no valid chat.")
        return True

    if not isinstance(sender, dict):
        sender = {}

    chat_id = chat.get("id")
    user_id = sender.get("id")

    text = message.get("text")

    if chat_id is None:
        logger.warning("Incoming message has no chat ID.")
        return True

    if not isinstance(text, str):
        return True

    text = text.strip()

    if not text:
        return True

    logger.info("Incoming Bale message received.")

    # ======================================
    # MY ID
    # ======================================

    if text == "/myid":

        if user_id is None:
            send_message(
                chat_id,
                "شناسه فرستنده در پیام دریافتی موجود نیست."
            )
            return True

        send_message(
            chat_id,
            f"شناسه کاربری شما:\n{user_id}\n\n"
            "برای تنظیم مدیر Nexa AI، این شناسه را در فایل .env "
            "در متغیر BALE_ADMIN_USER_ID قرار بده."
        )
        return True

    # ======================================
    # START COMMAND
    # ======================================

    if text == "/start":

        send_message(
            chat_id,
            "به Nexa AI خوش آمدی!\n\n"
            "Intelligence Beyond Limits\n\n"
            "من دستیار هوشمند Nexa AI هستم.\n\n"
            "جست‌وجوی پژوهشی:\n"
            "/research موضوع پژوهش\n\n"
            "ساخت گزارش:\n"
            "/report\n\n"
            "وضعیت موتور هوش مصنوعی (ویژه مدیر):\n"
            "/provider\n\n"
            "راهنما:\n"
            "/help\n\n"
            f"وضعیت موتور عمومی: {provider_mode}"
        )
        return True

    # ======================================
    # RESEARCH STATUS
    # ======================================

    if text == "/research" or text.startswith("/research "):

        query = text[len("/research"):].strip()

        if query:
            status_sent = send_message(
                chat_id,
                "در حال جست‌وجوی منابع پژوهشی هستم..."
            )

            if not status_sent:
                logger.warning(
                    "Research status message could not be delivered."
                )

    # ======================================
    # GATEWAY
    # ======================================

    try:

        result = gateway.handle_message(
            chat_id=chat_id,
            message=text,
            user_id=user_id
        )

        # Persist only an explicitly successful provider switch.
        if (
            text.startswith("/provider use ")
            and isinstance(result, str)
            and result.startswith(
                "Provider فعال با موفقیت تغییر کرد:"
            )
        ):

            selected_provider = provider_manager.get_active_provider()

            try:
                provider_manager.save_to_config(config_manager)

                provider_mode = (
                    "TEST"
                    if selected_provider is not None
                    and selected_provider.get_provider_name() == "MockProvider"
                    else "CONFIGURED"
                )

            except Exception:
                logger.exception(
                    "Could not persist active provider."
                )

                result += (
                    "\n\nهشدار: تغییر انجام شد، "
                    "اما ذخیره تنظیمات ناموفق بود."
                )

        delivered = send_message(chat_id, result)

        if not delivered:
            logger.warning(
                "Command completed, but its response could not be delivered. "
                "The update will be acknowledged to avoid repeating the command."
            )

        # Gateway processing has completed. Do not execute it again solely
        # because sending the reply failed.
        return True

    except Exception:
        logger.exception(
            "Gateway message processing failed."
        )

        send_message(
            chat_id,
            "در پردازش پیام خطایی رخ داد. "
            "لطفاً دوباره تلاش کن."
        )

        return False


# ==========================================
# MAIN BOT LOOP
# ==========================================

def process_update_with_retries(update):
    """Process one update with bounded retries and durable quarantine.

    Returns True when the update is safely acknowledged, including when it
    has been durably stored in the dead-letter queue.
    """

    if not isinstance(update, dict):
        logger.warning("Invalid update structure; cannot safely identify it.")
        return False

    update_id = update.get("update_id")

    if (
        isinstance(update_id, bool)
        or not isinstance(update_id, int)
    ):
        logger.warning("Update has an invalid update_id; cannot acknowledge it.")
        return False

    message = update.get("message")

    if message is None:
        update_retry_tracker.reset(update_id)
        return True

    while True:
        try:
            processed = handle_message(message)

            if processed is not True:
                raise RuntimeError("Message handler reported an unsuccessful result.")

            update_retry_tracker.reset(update_id)
            return True

        except Exception as error:
            should_retry = update_retry_tracker.should_retry(update_id)
            attempts = update_retry_tracker.get_attempts(update_id)

            if should_retry:
                delay = retry_policy.get_delay(attempts)
                logger.warning(
                    "Update %s failed (attempt %s). Retrying in %s seconds.",
                    update_id,
                    attempts,
                    delay
                )
                time.sleep(delay)
                continue

            # Persist the complete update before advancing the polling offset.
            # Store only the exception type, not its text, to avoid leaking
            # credentials or sensitive request details into the database.
            try:
                dead_letter_queue.add(
                    update_id=update_id,
                    payload=update,
                    attempts=attempts,
                    error=type(error).__name__
                )
            except Exception:
                logger.exception(
                    "Could not persist update %s in the dead-letter queue. "
                    "Offset will not be advanced.",
                    update_id
                )
                return False

            logger.error(
                "Update %s moved to dead-letter queue after %s failed attempts.",
                update_id,
                attempts
            )
            update_retry_tracker.reset(update_id)
            return True


def run_bot():

    if not TOKEN:
        logger.error("BALE_BOT_TOKEN not found in .env")
        return

    if not BALE_ADMIN_USER_ID:
        logger.warning(
            "BALE_ADMIN_USER_ID is not configured. "
            "Admin commands are disabled."
        )

    active_provider = provider_manager.get_active_provider()

    logger.info("========== NEXA AI BALE BOT ==========")
    logger.info("Bot is starting...")
    logger.info("Gateway initialized.")
    logger.info("Research Engine initialized.")
    logger.info("General AI Engine initialized.")
    logger.info(
        "Active Provider: %s",
        active_provider.get_provider_name()
        if active_provider else "None"
    )
    logger.info("Provider Mode: %s", provider_mode)
    logger.info("Pending dead-letter updates: %s", dead_letter_queue.count())
    logger.info("Press CTRL+C to stop.")
    logger.info("======================================")

    offset = None
    polling_failures = 0

    try:
        while True:
            try:
                updates = get_updates(offset)
                polling_failures = 0

                for update in updates:
                    if not isinstance(update, dict):
                        logger.warning(
                            "Malformed update received. It cannot be safely acknowledged."
                        )
                        continue

                    update_id = update.get("update_id")

                    if (
                        isinstance(update_id, bool)
                        or not isinstance(update_id, int)
                    ):
                        logger.warning(
                            "Update with invalid update_id received; offset unchanged."
                        )
                        continue

                    acknowledged = process_update_with_retries(update)

                    if not acknowledged:
                        # Stop this batch. The same update will be fetched again
                        # because the offset has deliberately not advanced.
                        break

                    # For a failed update, this happens only after the DLQ write
                    # has succeeded. For successful work, it follows processing.
                    offset = update_id + 1

            except KeyboardInterrupt:
                logger.info("Bot stopped by user.")
                break

            except requests.Timeout:
                polling_failures += 1
                delay = retry_policy.get_delay(polling_failures)
                logger.warning(
                    "Bale polling timed out. Retrying in %s seconds.",
                    delay
                )
                time.sleep(delay)

            except requests.RequestException as error:
                polling_failures += 1
                delay = retry_policy.get_delay(polling_failures)
                logger.error(
                    "Bale connection error. Error type: %s. Retrying in %s seconds.",
                    type(error).__name__,
                    delay
                )
                time.sleep(delay)

            except Exception:
                polling_failures += 1
                delay = retry_policy.get_delay(polling_failures)
                logger.exception(
                    "Unexpected bot error. Retrying in %s seconds.",
                    delay
                )
                time.sleep(delay)

    finally:
        session.close()
        logger.info("Bale HTTP session closed.")


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    run_bot()
