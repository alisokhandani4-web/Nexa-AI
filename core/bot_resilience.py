
class RetryPolicy:
    """Calculate bounded exponential retry delays."""

    def __init__(
        self,
        initial_delay=2,
        multiplier=2,
        max_delay=60
    ):
        if (
            isinstance(initial_delay, bool)
            or not isinstance(initial_delay, (int, float))
            or initial_delay <= 0
        ):
            raise ValueError("initial_delay must be positive.")

        if (
            isinstance(multiplier, bool)
            or not isinstance(multiplier, (int, float))
            or multiplier < 1
        ):
            raise ValueError("multiplier must be at least 1.")

        if (
            isinstance(max_delay, bool)
            or not isinstance(max_delay, (int, float))
            or max_delay <= 0
        ):
            raise ValueError("max_delay must be positive.")

        if max_delay < initial_delay:
            raise ValueError(
                "max_delay cannot be smaller than initial_delay."
            )

        self.initial_delay = float(initial_delay)
        self.multiplier = float(multiplier)
        self.max_delay = float(max_delay)

    def get_delay(self, attempt):
        """Return retry delay for a one-based attempt number."""

        if (
            isinstance(attempt, bool)
            or not isinstance(attempt, int)
            or attempt < 1
        ):
            raise ValueError("attempt must be a positive integer.")

        delay = self.initial_delay * (
            self.multiplier ** (attempt - 1)
        )

        return min(delay, self.max_delay)


class UpdateRetryTracker:
    """Track retry attempts for individual update IDs."""

    def __init__(self, max_attempts=3):
        if (
            isinstance(max_attempts, bool)
            or not isinstance(max_attempts, int)
            or max_attempts < 1
        ):
            raise ValueError(
                "max_attempts must be a positive integer."
            )

        self.max_attempts = max_attempts
        self._attempts = {}

    def should_retry(self, update_id):
        """Record one failed attempt and check retry eligibility."""

        if update_id is None:
            raise ValueError("update_id cannot be None.")

        attempts = self._attempts.get(update_id, 0) + 1
        self._attempts[update_id] = attempts

        return attempts <= self.max_attempts

    def get_attempts(self, update_id):
        return self._attempts.get(update_id, 0)

    def reset(self, update_id):
        self._attempts.pop(update_id, None)

    def clear(self):
        self._attempts.clear()
