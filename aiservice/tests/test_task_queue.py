import json, tempfile, threading, time, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from asr_service.infrastructure import storage


class TaskQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        storage.DATA_DIR = root
        storage.MODEL_DIR = root / "models"
        storage.DB_PATH = root / "asr.sqlite3"
        storage.init_db()
        from asr_service.services import task_queue

        self.queue = task_queue
        task_queue.TASK_DIR = root / "tasks"
        task_queue.POLL_SECONDS = 0.01
        task_queue._draining.clear()
        task_queue.DRAIN_SECONDS = 0.5

    def tearDown(self):
        self.queue._draining.clear()
        self.temp.cleanup()

    def test_idempotency_and_successful_lifecycle(self):
        self.queue.process_text = lambda model, text, operation, style, *_args: {"output": text}
        manager = self.queue.TaskManager()
        manager.start()
        try:
            first, created = self.queue.enqueue(
                "text",
                "fake",
                input_data={
                    "text": "سلام",
                    "operation": "correction",
                    "style": "formal",
                },
                idempotency_key="request-1",
            )
            second, duplicate = self.queue.enqueue(
                "text",
                "fake",
                input_data={
                    "text": "سلام",
                    "operation": "correction",
                    "style": "formal",
                },
                idempotency_key="request-1",
            )
            self.assertTrue(created)
            self.assertFalse(duplicate)
            self.assertEqual(first["task_id"], second["task_id"])
            for _ in range(200):
                task = self.queue.get_task(first["task_id"])
                if task["status"] == "succeeded":
                    break
                time.sleep(0.01)
            self.assertEqual("succeeded", task["status"])
            self.assertEqual("سلام", self.queue.public_task(task)["result"]["output"])
            usage = storage.row(
                "SELECT status,execution_log,result_json FROM usage WHERE id=?", (task["usage_id"],)
            )
            self.assertEqual("success", usage["status"])
            self.assertEqual("سلام", json.loads(usage["result_json"])["output"])
            messages = [
                event["message"] for event in json.loads(usage["execution_log"])
            ]
            self.assertTrue(any("queued" in message for message in messages))
            self.assertTrue(
                any("Completed successfully" in message for message in messages)
            )
        finally:
            manager.stop()

    def test_active_usage_page_contains_only_live_tasks_oldest_first(self):
        from asr_service.api.routers import analytics

        first, _ = self.queue.enqueue("text", "first", input_data={"text": "a"})
        second, _ = self.queue.enqueue("text", "second", input_data={"text": "b"})
        storage.execute(
            "INSERT INTO usage(created_at,model_id,status) VALUES(?,?,'success')",
            (storage.now(), "finished"),
        )
        page = analytics.usage(page=1, page_size=1, active=True)
        self.assertEqual(page["total"], 2)
        self.assertEqual(page["items"][0]["task_id"], first["task_id"])
        self.assertEqual(page["items"][0]["status"], "queued")
        page = analytics.usage(page=2, page_size=1, active=True)
        self.assertEqual(page["items"][0]["task_id"], second["task_id"])

    def test_history_filters_use_persisted_request_fields_and_all_models(self):
        from asr_service.api.routers import analytics

        text_task, _ = self.queue.enqueue(
            "text", "dorna", input_data={"text": "x", "operation": "minutes"},
            response_format="json", client_ip="203.0.113.10",
        )
        asr_task, _ = self.queue.enqueue(
            "asr", models=["shenava", "whisper"], input_data={}, response_format="vtt",
            client_ip="203.0.113.11",
        )
        text_page = analytics.usage(page=1, page_size=20, kind="text", operation="minutes")
        self.assertEqual([text_task["usage_id"]], [item["id"] for item in text_page["items"]])
        self.assertEqual("minutes", text_page["items"][0]["operation"])
        model_page = analytics.usage(page=1, page_size=20, model="whisper", response_format="vtt")
        self.assertEqual([asr_task["usage_id"]], [item["id"] for item in model_page["items"]])
        self.assertEqual("asr", model_page["items"][0]["kind"])
        options = analytics.usage_filters()
        self.assertIn("whisper", options["models"])
        self.assertIn("minutes", options["operations"])
        self.assertIn("203.0.113.10", options["client_ips"])

    def test_admin_history_indexes_cover_usage_relationships(self):
        indexes = {
            item["name"]
            for item in storage.rows(
                "SELECT name FROM sqlite_master WHERE type='index'"
            )
        }
        self.assertTrue(
            {
                "tasks_usage_idx",
                "tasks_status_usage_idx",
                "task_runs_usage_position_idx",
                "task_events_usage_id_idx",
                "request_failures_reason_id_idx",
                "request_failures_phase_id_idx",
                "request_failures_status_code_id_idx",
            }.issubset(indexes)
        )

    def test_llm_claims_are_parallel_but_globally_bounded(self):
        tasks = [
            self.queue.enqueue("chat", "fake", input_data={"messages": []})[0]
            for _ in range(self.queue.LLM_MAX_CONCURRENT + 1)
        ]
        manager = self.queue.TaskManager()
        claimed = [manager._claim(f"worker-{index}") for index in range(len(tasks))]
        self.assertEqual(self.queue.LLM_MAX_CONCURRENT, sum(item is not None for item in claimed))
        self.assertIsNone(claimed[-1])

    def test_asr_can_claim_a_shared_slot_while_llm_is_running(self):
        llm, _ = self.queue.enqueue("chat", "fake", input_data={"messages": []})
        asr, _ = self.queue.enqueue(
            "asr", "fake-asr", input_path="/tmp/audio.wav", input_data={}
        )

        manager = self.queue.TaskManager()
        self.assertEqual(llm["task_id"], manager._claim("llm-worker")["task_id"])
        claimed_asr = manager._claim("asr-worker")

        self.assertIsNotNone(claimed_asr)
        self.assertEqual(asr["task_id"], claimed_asr["task_id"])

    def test_failover_routes_using_the_next_model_run(self):
        task, _ = self.queue.enqueue("chat", models=["local-first", "remote-second"], input_data={"messages": []})
        first, second = self.queue.get_runs(task["task_id"])
        storage.execute("UPDATE task_runs SET status='failed' WHERE id=?", (first["id"],))
        with patch.object(self.queue, "uses_ninerouter", side_effect=lambda _kind, model: model == "remote-second"):
            claimed = self.queue.TaskManager()._claim("remote-worker", remote_only=True)
        self.assertIsNotNone(claimed)
        self.assertEqual(second["id"], claimed["run"]["id"])
        self.assertEqual("remote", claimed["run"]["device_type"])

    def test_eligible_task_after_one_hundred_ineligible_tasks_can_be_claimed(self):
        with patch.object(self.queue, "QUEUE_LIMIT", 200):
            for index in range(101):
                self.queue.enqueue("chat", f"local-{index}", input_data={"messages": []})
            remote, _ = self.queue.enqueue("chat", "remote-last", input_data={"messages": []})
        with patch.object(self.queue, "uses_ninerouter", side_effect=lambda _kind, model: model == "remote-last"):
            claimed = self.queue.TaskManager()._claim("remote-worker", remote_only=True)
        self.assertEqual(remote["task_id"], claimed["task_id"])

    def test_stale_worker_is_recovered_without_allowing_old_owner_to_complete(self):
        task, _ = self.queue.enqueue("chat", "local", input_data={"messages": []})
        manager = self.queue.TaskManager()
        claimed = manager._claim("old-worker")
        storage.execute(
            "UPDATE task_runs SET heartbeat_at='2000-01-01T00:00:00+00:00' WHERE id=?",
            (claimed["run"]["id"],),
        )
        manager._reap_stale()
        self.assertEqual("retrying", self.queue.get_runs(task["task_id"])[0]["status"])
        self.assertEqual(
            0,
            manager._update_owned_run(claimed["run"], "status='succeeded'", ()),
        )
        self.assertEqual("retrying", self.queue.get_task(task["task_id"])["status"])

    def test_idle_poll_does_not_take_the_write_lock_when_nothing_is_ready(self):
        self.assertFalse(self.queue._has_ready_work())
        self.assertIsNone(self.queue.TaskManager()._claim("worker"))
        self.queue.enqueue("chat", "local", input_data={"messages": []})
        self.assertTrue(self.queue._has_ready_work())

    def test_enqueue_wakes_an_idle_worker_before_the_poll_interval(self):
        self.queue.POLL_SECONDS = 30
        manager = self.queue.TaskManager()
        woke = threading.Event()

        def idle():
            manager._idle()
            woke.set()

        thread = threading.Thread(target=idle, daemon=True)
        thread.start()
        time.sleep(0.2)
        self.assertFalse(woke.is_set())
        self.queue.enqueue("chat", "local", input_data={"messages": []})
        self.assertTrue(woke.wait(2))

    def test_per_key_queue_limit_protects_other_keys(self):
        with patch.object(self.queue, "QUEUE_PER_KEY_LIMIT", 1):
            self.queue.enqueue("chat", "local", input_data={"messages": []}, api_key_id=7)
            with self.assertRaises(OverflowError):
                self.queue.enqueue("chat", "local", input_data={"messages": []}, api_key_id=7)
            other, created = self.queue.enqueue("chat", "local", input_data={"messages": []}, api_key_id=8)
        self.assertTrue(created)

    def test_default_queue_accepts_more_than_the_old_hundred_task_limit(self):
        self.assertGreaterEqual(self.queue.QUEUE_LIMIT, 1000)

    def test_draining_stops_new_claims_and_stop_waits_for_running_tasks(self):
        self.queue.enqueue("chat", "local", input_data={"messages": []})
        manager = self.queue.TaskManager()
        self.queue._draining.set()
        try:
            self.assertIsNone(manager._claim("worker"))
        finally:
            self.queue._draining.clear()
        claimed = manager._claim("worker")
        self.assertIsNotNone(claimed)
        with patch.object(self.queue, "DRAIN_SECONDS", 0.3):
            started = time.monotonic()
            manager.stop()
            self.assertGreaterEqual(time.monotonic() - started, 0.25)
        self.assertTrue(self.queue.is_draining())
        self.queue._draining.clear()

    def test_queue_stats_report_depth_and_oldest_waiting_age(self):
        self.assertEqual(0.0, self.queue.queue_stats()["oldest_waiting_seconds"])
        self.queue.enqueue("chat", "local", input_data={"messages": []})
        stats = self.queue.queue_stats()
        self.assertEqual([("chat", "queued", 1)], [(x["kind"], x["status"], x["n"]) for x in stats["counts"]])
        self.assertGreaterEqual(stats["oldest_waiting_seconds"], 0.0)

    def test_stop_releases_idle_workers(self):
        self.queue.POLL_SECONDS = 30
        manager = self.queue.TaskManager()
        woke = threading.Event()
        threading.Thread(target=lambda: (manager._idle(), woke.set()), daemon=True).start()
        time.sleep(0.2)
        manager.stop()
        self.assertTrue(woke.wait(2))

    def test_gpu_only_task_stays_queued_while_no_gpu_is_available(self):
        task, _ = self.queue.enqueue("chat", "local", input_data={"messages": []})
        with (
            patch.object(self.queue.gpu_runtime, "get_settings", return_value={"mode": "gpu"}),
            patch.object(self.queue.gpu_runtime, "cuda_model_family", return_value=True),
            patch.object(self.queue.gpu_runtime, "gpu_eligible", return_value=False),
        ):
            self.assertIsNone(self.queue.TaskManager()._claim("cpu-worker"))
        self.assertEqual("queued", self.queue.get_task(task["task_id"])["status"])

    def test_capacity_failure_requeues_without_consuming_an_attempt(self):
        task, _ = self.queue.enqueue("chat", "local", input_data={"messages": [], "options": {}})
        manager = self.queue.TaskManager()
        claimed = manager._claim("worker")
        storage.execute("UPDATE task_runs SET device_id='GPU-a',device_type='cuda' WHERE id=?", (claimed["run"]["id"],))
        claimed["run"]["device_id"] = "GPU-a"
        self.queue.chat_completion = lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("CUDA out of memory"))
        with patch.object(self.queue.gpu_runtime, "record_error"):
            manager._run(claimed, admitted_slot=object())
        run = self.queue.get_runs(task["task_id"])[0]
        self.assertEqual(("retrying", 0, 1), (run["status"], run["attempts"], run["requeues"]))
        self.assertEqual("retrying", self.queue.get_task(task["task_id"])["status"])

    def test_restart_recovery_gives_the_attempt_back_but_is_bounded(self):
        task, _ = self.queue.enqueue("chat", "local", input_data={"messages": []})
        manager = self.queue.TaskManager()
        manager._claim("worker")
        manager._recover()
        run = self.queue.get_runs(task["task_id"])[0]
        self.assertEqual(("retrying", 0, 1), (run["status"], run["attempts"], run["requeues"]))
        storage.execute("UPDATE task_runs SET status='processing',attempts=2,requeues=?", (self.queue.MAX_INTERRUPTIONS,))
        manager._recover()
        self.assertEqual("failed", self.queue.get_runs(task["task_id"])[0]["status"])

    def test_gpu_workers_are_started_when_a_gpu_appears_after_boot(self):
        manager = self.queue.TaskManager()
        spawned = []
        manager._spawn = lambda name, *args: spawned.append(name)
        with patch.object(self.queue.gpu_runtime, "discover_gpus", return_value=[]):
            manager._ensure_gpu_workers()
        self.assertEqual([], spawned)
        gpus = [{"uuid": "GPU-aaaaaaaa", "index": 0}, {"uuid": "GPU-bbbbbbbb", "index": 1}]
        with patch.object(self.queue.gpu_runtime, "discover_gpus", return_value=gpus):
            manager._ensure_gpu_workers()
            manager._ensure_gpu_workers()
        self.assertEqual(17, len(spawned))
        self.assertIn("gpu-split", spawned)

    def test_gpu_only_task_fails_actionably_after_the_gpu_wait_expires(self):
        task, _ = self.queue.enqueue("chat", "local", input_data={"messages": []})
        manager = self.queue.TaskManager()
        with (
            patch.object(self.queue, "GPU_UNAVAILABLE_TTL_SECONDS", 0),
            patch.object(self.queue.gpu_runtime, "get_settings", return_value={"mode": "gpu"}),
            patch.object(self.queue.gpu_runtime, "cuda_model_family", return_value=True),
            patch.object(self.queue.gpu_runtime, "gpu_eligible", return_value=False),
            patch.object(self.queue, "resolve_settings") as provider,
        ):
            claimed = manager._claim("cpu-worker")
            self.assertIsNone(claimed["run"]["device_type"])
            manager._run(claimed, admitted_slot=object())
        provider.assert_not_called()
        saved = self.queue.public_task(self.queue.get_task(task["task_id"]))
        self.assertEqual((saved["status"], saved["error_code"]), ("failed", "gpu_unavailable"))
        self.assertIn("change AISERVICE execution mode to Auto", saved["error"])

    def test_gpu_only_task_waits_for_compatible_gpu_capacity(self):
        self.queue.enqueue("chat", "local", input_data={"messages": []})
        with (
            patch.object(self.queue.gpu_runtime, "get_settings", return_value={"mode": "gpu"}),
            patch.object(self.queue.gpu_runtime, "cuda_model_family", return_value=True),
            patch.object(self.queue.gpu_runtime, "gpu_eligible", return_value=True),
        ):
            self.assertIsNone(self.queue.TaskManager()._claim("cpu-worker"))

    def test_cpu_worker_recovers_from_admission_monitor_error(self):
        manager = self.queue.TaskManager()
        with (
            patch.object(self.queue, "POLL_SECONDS", 0),
            patch.object(self.queue, "admission_allowed", side_effect=[OSError(), True]),
            patch.object(manager, "_claim", return_value={"task_id": "queued-task"}),
            patch.object(manager, "_run", side_effect=lambda *_: manager.stop_event.set()) as run,
        ):
            manager._loop("cpu-worker")
        run.assert_called_once()

    def test_stale_cancelled_worker_finishes_as_cancelled(self):
        task, _ = self.queue.enqueue("chat", "local", input_data={"messages": []})
        manager = self.queue.TaskManager()
        claimed = manager._claim("old-worker")
        storage.execute("UPDATE tasks SET cancel_requested=1 WHERE task_id=?", (task["task_id"],))
        storage.execute(
            "UPDATE task_runs SET heartbeat_at='2000-01-01T00:00:00+00:00' WHERE id=?",
            (claimed["run"]["id"],),
        )
        manager._reap_stale()
        self.assertEqual("cancelled", self.queue.get_task(task["task_id"])["status"])
        self.assertEqual("cancelled", self.queue.get_runs(task["task_id"])[0]["status"])

    def test_installed_local_model_wins_over_same_remote_identifier(self):
        model_dir = storage.MODEL_DIR
        local = model_dir / "whisper-large-v3"
        local.mkdir(parents=True)
        (local / ".complete").touch()

        with (
            patch.object(self.queue, "MODEL_DIR", model_dir),
            patch.object(self.queue, "is_configured_model", return_value=True),
        ):
            self.assertFalse(self.queue.uses_ninerouter("asr", "whisper-large-v3"))
            self.assertTrue(self.queue.uses_ninerouter("asr", "openai/whisper-1"))

    def test_single_plain_text_transcription_keeps_its_content_type_in_history(self):
        self.queue.TASK_DIR.mkdir(parents=True, exist_ok=True)
        audio = self.queue.TASK_DIR / "sample.wav"
        audio.write_bytes(b"RIFF")
        self.queue.transcribe = lambda *args, **kwargs: ("سلام", [], 1.0, 0.8)
        task, _ = self.queue.enqueue(
            "asr",
            "fake-asr",
            input_path=str(audio),
            input_data={"beam_size": 2, "vad_filter": True},
            response_format="text",
        )
        manager = self.queue.TaskManager()
        claimed = manager._claim("worker")
        self.assertIsNotNone(claimed)
        normalization = SimpleNamespace(normalize_transcription=lambda _path, result, _decode, **_options: result)
        with patch.dict("sys.modules", {"asr_service.services.speech_segmentation": normalization}):
            manager._run(claimed)
        usage = storage.row(
            "SELECT status,result_json,content_type FROM usage WHERE id=?",
            (task["usage_id"],),
        )
        self.assertEqual("success", usage["status"])
        self.assertEqual("سلام", json.loads(usage["result_json"]))
        self.assertEqual("text/plain", usage["content_type"])
        from asr_service.api.routers.analytics import usage_detail

        self.assertEqual("cpu", usage_detail(task["usage_id"])["runs"][0]["device_type"])

    def test_no_speech_result_fails_once_instead_of_retrying_as_success(self):
        self.queue.TASK_DIR.mkdir(parents=True, exist_ok=True)
        audio = self.queue.TASK_DIR / "silent.wav"
        audio.write_bytes(b"RIFF")

        def no_speech(*_args, **_kwargs):
            raise self.queue.NoSpeechDetectedError("No speech segments were detected")

        self.queue.transcribe = no_speech
        task, _ = self.queue.enqueue(
            "asr", "fake-asr", input_path=str(audio), input_data={"vad_filter": True}
        )
        manager = self.queue.TaskManager()
        claimed = manager._claim("worker")
        manager._run(claimed)
        run = self.queue.get_runs(task["task_id"])[0]
        self.assertEqual("failed", run["status"])
        self.assertEqual(1, run["attempts"])
        self.assertEqual("failed", self.queue.get_task(task["task_id"])["status"])

    def test_atomic_claim(self):
        task, _ = self.queue.enqueue(
            "text",
            "fake",
            input_data={"text": "x", "operation": "correction", "style": "formal"},
        )
        manager = self.queue.TaskManager()
        claimed = [manager._claim("a"), manager._claim("b")]
        self.assertEqual(1, sum(item is not None for item in claimed))
        self.assertEqual("running", self.queue.get_task(task["task_id"])["status"])

    def test_ready_task_is_not_blocked_by_an_older_retry_backoff(self):
        delayed, _ = self.queue.enqueue(
            "text", "fake", input_data={"text": "delayed", "operation": "correction", "style": "formal"}
        )
        ready, _ = self.queue.enqueue(
            "text", "fake", input_data={"text": "ready", "operation": "correction", "style": "formal"}
        )
        future = "2999-01-01T00:00:00+00:00"
        storage.execute(
            "UPDATE tasks SET status='retrying',available_at=? WHERE task_id=?", (future, delayed["task_id"])
        )
        storage.execute(
            "UPDATE task_runs SET status='retrying',available_at=? WHERE task_id=?", (future, delayed["task_id"])
        )

        claimed = self.queue.TaskManager()._claim("worker")

        self.assertEqual(ready["task_id"], claimed["task_id"])

    def test_recovery_closes_interrupted_direct_chat_usage(self):
        usage_id = storage.execute(
            "INSERT INTO usage(created_at,model_id,filename,status,response_format) VALUES(?,?,'chat.completions','processing','json')",
            (self.queue.now(), "fake"),
        )
        self.queue.TaskManager()._recover()
        usage = storage.row("SELECT status,error FROM usage WHERE id=?", (usage_id,))
        self.assertEqual("failed", usage["status"])
        self.assertIn("restarted", usage["error"])

    def test_cancel_all_active_marks_queued_and_running_tasks_terminal(self):
        running, _ = self.queue.enqueue(
            "text", "fake", input_data={"text": "q", "operation": "correction", "style": "formal"}
        )
        queued, _ = self.queue.enqueue(
            "text", "fake", input_data={"text": "r", "operation": "correction", "style": "formal"}
        )
        manager = self.queue.TaskManager()
        self.assertEqual(running["task_id"], manager._claim("worker")["task_id"])

        interrupted = self.queue.cancel_all_active()

        self.assertEqual({queued["task_id"], running["task_id"]}, {x["task_id"] for x in interrupted})
        for task in (queued, running):
            saved = self.queue.get_task(task["task_id"])
            self.assertEqual("cancelled", saved["status"])
            self.assertEqual(1, saved["cancel_requested"])
            self.assertEqual("failed", storage.row("SELECT status FROM usage WHERE id=?", (task["usage_id"],))["status"])

    def test_silero_multipart_contract_queues_known_models_before_installation(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from asr_service.api.routers import tasks

        app = FastAPI()
        app.include_router(tasks.router)
        app.dependency_overrides[tasks.authorize] = lambda: tasks.Principal(is_admin=True)
        with (
            patch.object(tasks, "MODEL_DIR", storage.MODEL_DIR),
            patch.object(tasks, "TASK_DIR", self.queue.TASK_DIR),
            patch.object(tasks, "configured_models", return_value=set()),
            TestClient(app) as client,
        ):
            options = {
                "models": ["shenava-koochik-v1-5-rnnt", "buzzasr-persian"],
                "segmenter": "silero_vad", "engine_profile": "telephony",
                "silero_threshold": "0.4",
            }
            files = {"file": ("call.wav", b"RIFF", "audio/wav")}
            response = client.post("/v1/audio/transcriptions", data=options, files=files)
            self.assertEqual(response.status_code, 202, response.text)
            task = self.queue.get_task(response.json()["task_id"])
            saved = json.loads(task["input_json"])
            self.assertEqual(saved["engine_profile"], "telephony")
            self.assertEqual(saved["silero_threshold"], 0.4)
            self.assertEqual(response.json()["models"], options["models"])
            invalid = client.post(
                "/v1/audio/transcriptions",
                data={**options, "engine_profile": "jalase_negar"}, files=files,
            )
            self.assertEqual(invalid.status_code, 422)

    def test_silero_multipart_accepts_whisper_and_rejects_non_asr_first_model(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from asr_service.api.routers import tasks

        app = FastAPI()
        app.include_router(tasks.router)
        app.dependency_overrides[tasks.authorize] = lambda: tasks.Principal(is_admin=True)
        files = {"file": ("call.wav", b"RIFF", "audio/wav")}
        with (
            patch.object(tasks, "MODEL_DIR", storage.MODEL_DIR),
            patch.object(tasks, "TASK_DIR", self.queue.TASK_DIR),
            patch.object(tasks, "configured_models", return_value={"remote-asr"}),
            TestClient(app) as client,
        ):
            accepted = client.post(
                "/v1/audio/transcriptions",
                data={"models": ["whisper-persian-v4", "shenava-koochik-v1-5-rnnt"],
                      "segmenter": "silero_vad"},
                files=files,
            )
            self.assertEqual(accepted.status_code, 202, accepted.text)
            self.assertEqual(
                accepted.json()["models"], ["whisper-persian-v4", "shenava-koochik-v1-5-rnnt"]
            )
            # A model that exists only on 9Router cannot cut Silero spans locally.
            rejected = client.post(
                "/v1/audio/transcriptions",
                data={"models": ["remote-asr"], "segmenter": "silero_vad"}, files=files,
            )
            self.assertEqual(rejected.status_code, 422)
            self.assertIn("Whisper", rejected.json()["detail"])

    def _silero_task(self):
        path = Path(self.temp.name) / "call.wav"
        path.touch()
        task, _ = self.queue.enqueue(
            "asr", models=["shenava-koochik-v1-5-rnnt", "buzzasr-persian"],
            input_data={"segmenter": "silero_vad", "silero_threshold": 0.4},
            input_path=str(path), response_format="verbose_json",
        )
        return task

    def test_silero_claims_cpu_and_keeps_native_span_timestamps(self):
        task = self._silero_task()
        manager = self.queue.TaskManager()
        segments = [{"id": 0, "start": 0.2, "end": 0.5, "text": "سلام",
                     "timestamp_source": "silero_vad"}]
        with (
            patch.object(self.queue.gpu_runtime, "get_settings", return_value={"mode": "gpu"}),
            patch.object(self.queue, "transcribe", return_value=("سلام", segments, 1.0, 0.3)) as decode,
            patch("asr_service.services.speech_segmentation.normalize_transcription") as normalize,
        ):
            self.assertIsNone(manager._claim("gpu", "test-device"))
            claimed = manager._claim("cpu")
            self.assertEqual(claimed["run"]["device_reason"], "silero_vad_cpu")
            manager._run(claimed, admitted_slot=object())
        self.assertEqual(decode.call_args.kwargs["silero_threshold"], 0.4)
        normalize.assert_not_called()
        result = self.queue.public_task(self.queue.get_task(task["task_id"]))["result"]
        self.assertEqual(result["results"][0]["result"]["segments"], segments)

    def test_silero_whisper_is_local_and_not_pinned_to_cpu_only(self):
        path = Path(self.temp.name) / "whisper.wav"
        path.touch()
        task, _ = self.queue.enqueue(
            "asr", models=["whisper-persian-v4"],
            input_data={"segmenter": "silero_vad", "beam_size": 3},
            input_path=str(path), response_format="verbose_json",
        )
        manager = self.queue.TaskManager()
        segments = [{"id": 0, "start": 0.2, "end": 0.5, "text": "سلام",
                     "timestamp_source": "silero_vad", "avg_logprob": -0.2}]
        with (
            patch.object(self.queue.gpu_runtime, "get_settings", return_value={"mode": "cpu"}),
            # A configured 9Router route must not steal a Silero span job for a local model.
            patch.object(self.queue, "uses_ninerouter", return_value=True),
            patch.object(self.queue, "NineRouterClient") as remote,
            patch.object(self.queue, "transcribe", return_value=("سلام", segments, 1.0, 0.3)) as decode,
            patch("asr_service.services.speech_segmentation.normalize_transcription") as normalize,
        ):
            claimed = manager._claim("cpu")
            self.assertNotEqual(claimed["run"]["device_reason"], "silero_vad_cpu")
            manager._run(claimed, admitted_slot=object())
        remote.assert_not_called()
        normalize.assert_not_called()
        self.assertEqual(decode.call_args.args[1], "whisper-persian-v4")
        self.assertEqual(decode.call_args.kwargs["segmenter"], "silero_vad")
        result = self.queue.public_task(self.queue.get_task(task["task_id"]))["result"]
        self.assertEqual(result["segments"], segments)

    def test_silero_silence_is_terminal_without_fallback(self):
        task = self._silero_task()
        manager = self.queue.TaskManager()
        with patch.object(self.queue, "transcribe", side_effect=self.queue.NoSpeechDetectedError):
            manager._run(manager._claim("cpu"), admitted_slot=object())
        status = self.queue.public_task(self.queue.get_task(task["task_id"]))
        self.assertEqual((status["status"], status["error_code"]), ("failed", "asr_no_speech"))
        self.assertEqual(
            [run["status"] for run in self.queue.get_runs(task["task_id"])],
            ["failed", "skipped"],
        )

    def test_diarize_runs_on_cpu_and_reports_both_timestamp_shapes(self):
        from asr_service.services.speech_segmentation import SpeechRegion

        path = Path(self.temp.name) / "meeting.wav"
        path.touch()
        task, _ = self.queue.enqueue(
            "diarize", models=["sherpa-diarization-2speaker"],
            input_data={"num_speakers": 2}, input_path=str(path),
        )
        manager = self.queue.TaskManager()
        regions = [SpeechRegion(0.5, 1.75, 0), SpeechRegion(2.0, 3.5, 1),
                   SpeechRegion(4.0, 4.5, 0)]

        def fake_regions(*_args, **kwargs):
            kwargs["progress"](1.0)
            return regions

        with (
            # No GPU and no 9Router: the claim must still be taken by the CPU lane.
            patch.object(self.queue.gpu_runtime, "get_settings", return_value={"mode": "cpu"}),
            patch.object(self.queue, "uses_ninerouter", side_effect=AssertionError("no route")),
            patch("asr_service.services.speech_segmentation.diarization_regions",
                  side_effect=fake_regions) as regions_fn,
        ):
            claimed = manager._claim("cpu")
            self.assertEqual(claimed["run"]["device_type"], "cpu")
            manager._run(claimed, admitted_slot=object())
        self.assertEqual(regions_fn.call_args.kwargs["num_speakers"], 2)
        self.assertEqual(self.queue.get_task(task["task_id"])["progress"], 1.0)
        result = self.queue.public_task(self.queue.get_task(task["task_id"]))["result"]
        self.assertEqual(result["num_speakers"], 2)
        self.assertEqual(result["speakers"], [{"id": 0}, {"id": 1}])
        self.assertEqual(
            [(row["start_ms"], row["end_ms"], row["speaker_id"]) for row in result["segments"]],
            [(500, 1750, 0), (2000, 3500, 1), (4000, 4500, 0)],
        )
        self.assertEqual(result["segments"][0]["start"], 0.5)

    def test_diarize_removes_its_materialized_input(self):
        path = Path(self.temp.name) / "meeting.wav"
        path.touch()
        task, _ = self.queue.enqueue(
            "diarize", models=["sherpa-diarization-2speaker"], input_path=str(path),
        )
        manager = self.queue.TaskManager()
        with (
            patch.object(self.queue.gpu_runtime, "get_settings", return_value={"mode": "cpu"}),
            patch.object(self.queue, "_materialize_input",
                         return_value=(str(path), True)),
            patch("asr_service.services.speech_segmentation.diarization_regions",
                  side_effect=RuntimeError("model bundle missing")),
        ):
            manager._run(manager._claim("cpu"), admitted_slot=object())
        # A missing model leaves the run retryable, and the spooled copy is cleaned
        # up either way rather than being left behind for the retry to trip over.
        self.assertEqual(self.queue.get_task(task["task_id"])["status"], "retrying")
        self.assertFalse(path.exists())

    def test_unavailable_silero_model_advances_to_fallback(self):
        task = self._silero_task()
        manager = self.queue.TaskManager()
        with patch.object(self.queue, "transcribe", side_effect=self.queue.AsrModelUnavailableError):
            manager._run(manager._claim("cpu"), admitted_slot=object())
        saved = self.queue.get_task(task["task_id"])
        self.assertEqual(saved["status"], "queued")
        self.assertEqual(manager._claim("cpu")["run"]["model_id"], "buzzasr-persian")

    def test_first_success_skips_remaining_failover_models(self):
        calls = []
        self.queue.process_text = lambda model, text, operation, style, *_args: (
            calls.append(model) or {"corrected_text": model, "uncertain_items": []}
        )
        task, _ = self.queue.enqueue(
            "text",
            models=["first", "second", "third"],
            input_data={"text": "سلام", "operation": "correction", "style": "formal"},
        )
        manager = self.queue.TaskManager()
        manager.start()
        try:
            for _ in range(300):
                current = self.queue.get_task(task["task_id"])
                if current["status"] in self.queue.TERMINAL:
                    break
                time.sleep(0.01)
            self.assertEqual("succeeded", current["status"])
            self.assertEqual(["first"], calls)
            runs = self.queue.get_runs(task["task_id"])
            self.assertEqual([0, 1, 2], [x["position"] for x in runs])
            self.assertEqual(
                ["succeeded", "skipped", "skipped"],
                [x["status"] for x in runs],
            )
            self.assertEqual(
                [None, "failover_not_needed", "failover_not_needed"],
                [x["error"] for x in runs],
            )
            result = self.queue.public_task(current)["result"]
            self.assertEqual(
                ["first", "second", "third"], [x["model"] for x in result["results"]]
            )
        finally:
            manager.stop()

    def test_failed_model_falls_back_and_stops_after_success(self):
        old_attempts = self.queue.MAX_ATTEMPTS
        self.queue.MAX_ATTEMPTS = 1
        calls = []

        def process(model, text, operation, style, *_args):
            calls.append(model)
            if model == "bad":
                raise RuntimeError("broken")
            return {"corrected_text": model, "uncertain_items": []}

        self.queue.process_text = process
        task, _ = self.queue.enqueue(
            "text",
            models=["bad", "good", "later"],
            input_data={"text": "x", "operation": "correction", "style": "formal"},
        )
        manager = self.queue.TaskManager()
        manager.start()
        try:
            for _ in range(300):
                current = self.queue.get_task(task["task_id"])
                if current["status"] in self.queue.TERMINAL:
                    break
                time.sleep(0.01)
            self.assertEqual("succeeded", current["status"])
            self.assertEqual(["bad", "good"], calls)
            self.assertEqual(
                ["failed", "succeeded", "skipped"],
                [x["status"] for x in self.queue.get_runs(task["task_id"])],
            )
            self.assertIsNone(current["error"])
            self.assertIsNotNone(self.queue.public_task(current)["result_url"])
        finally:
            manager.stop()
            self.queue.MAX_ATTEMPTS = old_attempts

    def test_all_failed_models_return_aggregated_failure(self):
        old_attempts = self.queue.MAX_ATTEMPTS
        self.queue.MAX_ATTEMPTS = 1

        def process(model, *_args, **_kwargs):
            raise RuntimeError(f"{model} failed")

        self.queue.process_text = process
        task, _ = self.queue.enqueue(
            "text",
            models=["first", "second"],
            input_data={"text": "x", "operation": "correction", "style": "formal"},
        )
        manager = self.queue.TaskManager()
        manager.start()
        try:
            for _ in range(300):
                current = self.queue.get_task(task["task_id"])
                if current["status"] in self.queue.TERMINAL:
                    break
                time.sleep(0.01)
            self.assertEqual("failed", current["status"])
            self.assertEqual(
                ["failed", "failed"],
                [run["status"] for run in self.queue.get_runs(task["task_id"])],
            )
            self.assertIn("first:", current["error"])
            self.assertIn("second:", current["error"])
        finally:
            manager.stop()
            self.queue.MAX_ATTEMPTS = old_attempts

    def test_idempotency_rejects_different_fingerprint(self):
        self.queue.enqueue(
            "text",
            models=["a"],
            input_data={"text": "x"},
            idempotency_key="same",
            request_fingerprint="one",
        )
        with self.assertRaises(self.queue.IdempotencyConflict):
            self.queue.enqueue(
                "text",
                models=["b"],
                input_data={"text": "x"},
                idempotency_key="same",
                request_fingerprint="two",
            )

    def test_idempotency_keys_are_isolated_between_customers(self):
        first, _ = self.queue.enqueue(
            "text",
            models=["a"],
            input_data={"text": "x"},
            idempotency_key="shared-client-value",
            request_fingerprint="one",
            api_key_id=10,
        )
        second, _ = self.queue.enqueue(
            "text",
            models=["a"],
            input_data={"text": "x"},
            idempotency_key="shared-client-value",
            request_fingerprint="one",
            api_key_id=20,
        )
        duplicate, created = self.queue.enqueue(
            "text",
            models=["a"],
            input_data={"text": "x"},
            idempotency_key="shared-client-value",
            request_fingerprint="one",
            api_key_id=10,
        )
        self.assertNotEqual(first["task_id"], second["task_id"])
        self.assertFalse(created)
        self.assertEqual(first["task_id"], duplicate["task_id"])

    def test_recovery_finalizes_crash_after_successful_failover_run(self):
        task, _ = self.queue.enqueue(
            "text",
            models=["one", "two"],
            input_data={"text": "x", "operation": "correction", "style": "formal"},
        )
        first = self.queue.get_runs(task["task_id"])[0]
        storage.execute(
            "UPDATE task_runs SET status='succeeded',result_json='{}' WHERE id=?",
            (first["id"],),
        )
        storage.execute(
            "UPDATE tasks SET status='running' WHERE task_id=?", (task["task_id"],)
        )
        self.queue.TaskManager()._recover()
        self.assertEqual("succeeded", self.queue.get_task(task["task_id"])["status"])
        self.assertEqual(
            ["succeeded", "skipped"],
            [x["status"] for x in self.queue.get_runs(task["task_id"])],
        )

    def test_retry_backoff_cannot_be_overtaken_by_later_model(self):
        task, _ = self.queue.enqueue(
            "text", models=["first", "second"], input_data={"text": "x"}
        )
        first = self.queue.get_runs(task["task_id"])[0]
        storage.execute(
            "UPDATE task_runs SET status='retrying',available_at='9999-12-31T00:00:00+00:00' WHERE id=?",
            (first["id"],),
        )
        storage.execute(
            "UPDATE tasks SET status='retrying',available_at=? WHERE task_id=?",
            (storage.now(), task["task_id"]),
        )
        self.assertIsNone(self.queue.TaskManager()._claim("worker"))
        self.assertEqual(
            ["retrying", "pending"],
            [x["status"] for x in self.queue.get_runs(task["task_id"])],
        )

    def test_init_db_backfills_legacy_task_as_one_run(self):
        stamp = storage.now()
        with storage.closing(storage.connect()) as db, db:
            db.execute("DROP TABLE task_run_events")
            db.execute("DROP TABLE task_events")
            db.execute("DROP TABLE task_runs")
            db.execute("DROP TABLE schema_migrations")
            usage_id = db.execute(
                "INSERT INTO usage(created_at,model_id,status) VALUES(?,?,'success')",
                (stamp, "legacy-model"),
            ).lastrowid
            db.execute(
                """INSERT INTO tasks(task_id,kind,status,created_at,available_at,updated_at,model_id,max_attempts,usage_id)
                   VALUES('legacy','text','succeeded',?,?,?,'legacy-model',2,?)""",
                (stamp, stamp, stamp, usage_id),
            )
        storage.init_db()
        runs = storage.rows(
            "SELECT position,model_id,status FROM task_runs WHERE task_id='legacy'"
        )
        self.assertEqual(
            [{"position": 0, "model_id": "legacy-model", "status": "succeeded"}],
            runs,
        )

    def test_queue_limit_is_atomic_under_concurrent_admission(self):
        old_limit = self.queue.QUEUE_LIMIT
        self.queue.QUEUE_LIMIT = 1
        barrier = threading.Barrier(3)
        accepted = []
        rejected = []

        def submit(index):
            barrier.wait()
            try:
                accepted.append(
                    self.queue.enqueue(
                        "text", models=[f"m{index}"], input_data={"text": "x"}
                    )[0]
                )
            except OverflowError:
                rejected.append(index)

        threads = [threading.Thread(target=submit, args=(i,)) for i in range(2)]
        try:
            for thread in threads:
                thread.start()
            barrier.wait()
            for thread in threads:
                thread.join()
            self.assertEqual(1, len(accepted))
            self.assertEqual(1, len(rejected))
        finally:
            self.queue.QUEUE_LIMIT = old_limit

    def test_queue_rejects_audio_bytes_beyond_weighted_capacity(self):
        with patch.object(self.queue, "QUEUE_MAX_AUDIO_BYTES", 10):
            self.queue.enqueue(
                "asr", models=["first"], input_data={}, audio_bytes=6
            )
            with self.assertRaises(OverflowError):
                self.queue.enqueue(
                    "asr", models=["second"], input_data={}, audio_bytes=5
                )

    def test_queue_rejects_model_runs_beyond_weighted_capacity(self):
        with patch.object(self.queue, "QUEUE_MAX_MODEL_RUNS", 2):
            self.queue.enqueue("text", models=["one", "two"], input_data={})
            with self.assertRaises(OverflowError):
                self.queue.enqueue("text", models=["three"], input_data={})

    def test_history_runs_survive_task_ttl_deletion(self):
        task, _ = self.queue.enqueue(
            "text", models=["one", "two"], input_data={"text": "x"}
        )
        usage_id = task["usage_id"]
        storage.execute("DELETE FROM tasks WHERE task_id=?", (task["task_id"],))
        runs = storage.rows(
            "SELECT task_id,model_id FROM task_runs WHERE usage_id=? ORDER BY position",
            (usage_id,),
        )
        self.assertEqual(["one", "two"], [x["model_id"] for x in runs])
        self.assertTrue(all(x["task_id"] is None for x in runs))
        events = storage.rows(
            "SELECT task_id,message FROM task_events WHERE usage_id=?", (usage_id,)
        )
        self.assertTrue(events)
        self.assertTrue(all(x["task_id"] is None for x in events))


if __name__ == "__main__":
    unittest.main()
