
import tempfile
from pathlib import Path

from core.dead_letter_queue import DeadLetterQueue


def test_add_and_get():
    with tempfile.TemporaryDirectory() as temp:
        queue = DeadLetterQueue(
            Path(temp) / "dead_letters.db"
        )

        update = {
            "update_id": 101,
            "message": {"text": "سلام"}
        }

        queue.add(101, update, 3, "ProcessingError")

        result = queue.get(101)

        assert result is not None
        assert result["update_id"] == 101
        assert result["payload"] == update
        assert result["attempts"] == 3


def test_duplicate_update_id():
    with tempfile.TemporaryDirectory() as temp:
        queue = DeadLetterQueue(
            Path(temp) / "dead_letters.db"
        )

        queue.add(101, {"text": "اول"}, 1, "Error")
        queue.add(101, {"text": "دوم"}, 2, "Error")

        assert queue.count() == 1
        assert queue.get(101)["payload"] == {"text": "دوم"}


def test_persistence_after_reopening():
    with tempfile.TemporaryDirectory() as temp:
        db_path = Path(temp) / "dead_letters.db"

        queue1 = DeadLetterQueue(db_path)
        queue1.add(102, {"text": "test"}, 2, "Error")

        queue2 = DeadLetterQueue(db_path)

        assert queue2.count() == 1
        assert queue2.get(102)["payload"] == {"text": "test"}


def test_list_items():
    with tempfile.TemporaryDirectory() as temp:
        queue = DeadLetterQueue(
            Path(temp) / "dead_letters.db"
        )

        queue.add(101, {"text": "A"}, 1, "Error")
        queue.add(102, {"text": "B"}, 2, "Error")

        items = queue.list_items()

        assert len(items) == 2
        assert {item["update_id"] for item in items} == {101, 102}


def test_remove():
    with tempfile.TemporaryDirectory() as temp:
        queue = DeadLetterQueue(
            Path(temp) / "dead_letters.db"
        )

        queue.add(101, {"text": "test"}, 1, "Error")

        assert queue.remove(101) is True
        assert queue.remove(101) is False
        assert queue.count() == 0


def test_clear():
    with tempfile.TemporaryDirectory() as temp:
        queue = DeadLetterQueue(
            Path(temp) / "dead_letters.db"
        )

        queue.add(101, {"text": "A"}, 1, "Error")
        queue.add(102, {"text": "B"}, 1, "Error")

        queue.clear()

        assert queue.count() == 0


def test_invalid_update_id():
    with tempfile.TemporaryDirectory() as temp:
        queue = DeadLetterQueue(
            Path(temp) / "dead_letters.db"
        )

        try:
            queue.add(True, {}, 1, "Error")
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid update_id was accepted")


def test_invalid_attempts():
    with tempfile.TemporaryDirectory() as temp:
        queue = DeadLetterQueue(
            Path(temp) / "dead_letters.db"
        )

        try:
            queue.add(101, {}, 0, "Error")
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid attempts was accepted")


def test_invalid_limit():
    with tempfile.TemporaryDirectory() as temp:
        queue = DeadLetterQueue(
            Path(temp) / "dead_letters.db"
        )

        try:
            queue.list_items(0)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid limit was accepted")


if __name__ == "__main__":
    tests = [
        test_add_and_get,
        test_duplicate_update_id,
        test_persistence_after_reopening,
        test_list_items,
        test_remove,
        test_clear,
        test_invalid_update_id,
        test_invalid_attempts,
        test_invalid_limit,
    ]

    for test in tests:
        test()

    print(f"All {len(tests)} DeadLetterQueue tests passed.")
