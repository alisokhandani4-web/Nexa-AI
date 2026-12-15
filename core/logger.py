
import logging
from pathlib import Path


class NexaLogger:
    """Centralized logging system for Nexa AI."""

    def __init__(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.logs_dir = self.project_root / "logs"
        self.log_file = self.logs_dir / "nexa.log"

        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger("NexaAI")

        if not self.logger.handlers:
            self.logger.setLevel(logging.DEBUG)

            formatter = logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s"
            )

            file_handler = logging.FileHandler(
                self.log_file,
                encoding="utf-8"
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(formatter)

            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.ERROR)
            console_handler.setFormatter(formatter)

            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)

            self.logger.propagate = False

    def info(self, message):
        self.logger.info(message)

    def warning(self, message):
        self.logger.warning(message)

    def error(self, message):
        self.logger.error(message)

    def debug(self, message):
        self.logger.debug(message)

    def exception(self, message):
        self.logger.exception(message)


if __name__ == "__main__":
    logger = NexaLogger()

    logger.info("Nexa AI Logger initialized.")
    logger.warning("This is a test warning.")
    logger.error("This is a test error.")

    print("Logger test completed.")
    print(f"Log file: {logger.log_file}")
