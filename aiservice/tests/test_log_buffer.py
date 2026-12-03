import logging
import unittest

from asr_service.api.routers.logs import _levels, export_logs, list_logs
from asr_service.infrastructure.log_buffer import RingBufferHandler, record_to_item


def _record(
    message: str, level: int = logging.INFO, name: str = "asr_service.test"
) -> logging.LogRecord:
    return logging.LogRecord(
        name=name,
        level=level,
        pathname=__file__,
        lineno=1,
        msg=message,
        args=(),
        exc_info=None,
    )


class RecordRedactionTests(unittest.TestCase):
    def test_bearer_and_api_key_values_are_redacted(self) -> None:
        item = record_to_item(_record("Authorization: Bearer abcdefgh12345678 api_key=super-secret"))
        self.assertNotIn("abcdefgh12345678", item["message"])
        self.assertNotIn("super-secret", item["message"])
        self.assertIn("[REDACTED]", item["message"])

    def test_extra_fields_are_captured(self) -> None:
        record = _record("task finished")
        record.task_id = "task-1"
        item = record_to_item(record)
        self.assertEqual(item["fields"]["task_id"], "task-1")
        self.assertEqual(item["level"], "info")
        self.assertEqual(item["logger"], "asr_service.test")

    def test_warning_level_is_normalised(self) -> None:
        item = record_to_item(_record("slow", logging.WARNING))
        self.assertEqual(item["level"], "warn")


class RingBufferTests(unittest.TestCase):
    def test_keeps_only_the_newest_records(self) -> None:
        buffer = RingBufferHandler(capacity=3)
        for index in range(5):
            buffer.emit(_record(f"line {index}"))
        items = buffer.snapshot(limit=10)
        self.assertEqual([item["message"] for item in items], ["line 2", "line 3", "line 4"])
        self.assertEqual(buffer.meta()["dropped"], 2)

    def test_filters_by_level_and_search(self) -> None:
        buffer = RingBufferHandler(capacity=50)
        buffer.emit(_record("ok", logging.INFO))
        buffer.emit(_record("transcription failed", logging.ERROR))
        self.assertEqual(len(buffer.snapshot(levels=["error"])), 1)
        self.assertEqual(len(buffer.snapshot(query="transcription")), 1)
        self.assertEqual(len(buffer.snapshot(query="nothing")), 0)

    def test_clear_empties_without_resetting_total(self) -> None:
        buffer = RingBufferHandler(capacity=10)
        buffer.emit(_record("one"))
        buffer.clear()
        self.assertEqual(buffer.retained, 0)
        self.assertEqual(buffer.meta()["total_seen"], 1)

    def test_skips_the_console_own_access_lines(self) -> None:
        buffer = RingBufferHandler(capacity=10)
        buffer.emit(_record('GET /api/logs?limit=500 HTTP/1.1', name="uvicorn.access"))
        buffer.emit(_record("GET /admin/logs HTTP/1.1", name="uvicorn.access"))
        self.assertEqual(buffer.retained, 0)
        # A normal application record that happens to mention the path is still kept.
        buffer.emit(_record("reading /api/logs failed"))
        self.assertEqual(buffer.retained, 1)


class LogsEndpointTests(unittest.TestCase):
    def test_parses_level_lists(self) -> None:
        self.assertEqual(_levels("error, warning, fatal"), ["error", "warn", "fatal"])
        self.assertEqual(_levels("nonsense"), [])
        self.assertEqual(_levels(None), [])

    def test_returns_buffered_records_and_meta(self) -> None:
        from asr_service.infrastructure import log_buffer

        buffer = log_buffer.handler()
        buffer.clear()
        buffer.emit(_record("endpoint smoke"))
        payload = list_logs(level="info", q="endpoint", limit=50)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["items"][0]["message"], "endpoint smoke")
        self.assertIn("capacity", payload["meta"])

    def test_export_returns_a_dated_text_attachment(self) -> None:
        from asr_service.infrastructure import log_buffer

        buffer = log_buffer.handler()
        buffer.clear()
        buffer.emit(_record("export smoke"))
        response = export_logs(level=None, q="export", limit=50)
        body = bytes(response.body).decode("utf-8")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/plain", response.headers["content-type"])
        self.assertIn(".txt", response.headers["content-disposition"])
        self.assertIn("# generated_at:", body)
        self.assertIn("export smoke", body)


if __name__ == "__main__":
    unittest.main()
