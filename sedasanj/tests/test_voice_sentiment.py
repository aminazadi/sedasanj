from __future__ import annotations

import asyncio
import time
from types import SimpleNamespace

import pytest

from app.schemas import InsightsOut
from app.sentiment import merge_sentiment_profile
from app.services.provider_errors import ProviderError
from worker_emotion.engine import Emotion2VecEngine, EmotionPrediction, parse_prediction
from worker_emotion.main import (
    AudioWindow,
    build_audio_windows,
    build_voice_profile,
    ensure_sentiment_windows,
)


def test_emotion2vec_scores_are_mapped_to_product_labels() -> None:
    prediction = parse_prediction(
        {
            "labels": [
                "angry",
                "disgusted",
                "fearful",
                "happy",
                "neutral",
                "other",
                "sad",
                "surprised",
                "unknown",
            ],
            "scores": [0.05, 0.05, 0.05, 0.7, 0.05, 0.02, 0.04, 0.02, 0.02],
        }
    )

    assert prediction.label == "happy"
    assert prediction.score == pytest.approx(0.7)
    assert sum(prediction.probabilities.values()) == pytest.approx(1.0)
    assert 0.75 < prediction.valence < 1.0


def test_emotion2vec_rejects_malformed_results() -> None:
    with pytest.raises(RuntimeError, match="aligned labels and scores"):
        parse_prediction({"labels": ["happy"], "scores": []})


def test_audio_windows_follow_speaker_turns_and_bound_long_audio() -> None:
    utterances = [
        SimpleNamespace(channel=0, t_start_ms=0, t_end_ms=3500),
        SimpleNamespace(channel=0, t_start_ms=3700, t_end_ms=9100),
        SimpleNamespace(channel=1, t_start_ms=1200, t_end_ms=2600),
    ]

    windows = build_audio_windows(
        utterances,  # type: ignore[arg-type]
        duration_ms=10_000,
        max_window_ms=4_000,
        min_window_ms=1_000,
        max_windows=10,
    )

    caller = [window for window in windows if window.channel == 0]
    agent = [window for window in windows if window.channel == 1]
    assert [(window.t_start_ms, window.t_end_ms) for window in caller] == [
        (0, 4_000),
        (4_000, 8_000),
        (8_000, 9_100),
    ]
    assert [(window.t_start_ms, window.t_end_ms) for window in agent] == [(1_200, 2_600)]


def test_audio_windows_skip_zero_length_utterances() -> None:
    utterances = [
        SimpleNamespace(channel=0, t_start_ms=0, t_end_ms=0),
        SimpleNamespace(channel=0, t_start_ms=500, t_end_ms=500),
        SimpleNamespace(channel=1, t_start_ms=100, t_end_ms=0),
    ]

    windows = build_audio_windows(
        utterances,  # type: ignore[arg-type]
        duration_ms=10_000,
        max_window_ms=4_000,
        min_window_ms=1_000,
        max_windows=10,
    )

    assert windows == []


def test_audio_windows_cap_the_whole_call_not_each_channel() -> None:
    utterances = [
        SimpleNamespace(channel=channel, t_start_ms=index * 1_000, t_end_ms=index * 1_000 + 900)
        for channel in (0, 1)
        for index in range(20)
    ]

    windows = build_audio_windows(
        utterances,  # type: ignore[arg-type]
        duration_ms=20_000,
        max_window_ms=4_000,
        min_window_ms=1_000,
        max_windows=10,
    )

    assert len(windows) == 10
    # The caller's track is kept whole first, so its trajectory stays complete.
    assert len({window.channel for window in windows if window.channel == 0}) == 1


def test_audio_windows_share_the_cap_between_channels() -> None:
    utterances = [
        SimpleNamespace(channel=channel, t_start_ms=index * 1_000, t_end_ms=index * 1_000 + 900)
        for channel in (0, 1)
        for index in range(40)
    ]

    windows = build_audio_windows(
        utterances,  # type: ignore[arg-type]
        duration_ms=40_000,
        max_window_ms=4_000,
        min_window_ms=1_000,
        max_windows=20,
    )

    caller = [window for window in windows if window.channel == 0]
    agent = [window for window in windows if window.channel == 1]
    assert len(windows) == 20
    assert len(caller) == 10
    assert len(agent) == 10
    # Both tracks are sampled across the whole call, not cut from its start.
    assert max(window.t_start_ms for window in caller) >= 30_000
    assert max(window.t_start_ms for window in agent) >= 30_000


def test_audio_windows_below_the_cap_keep_every_channel() -> None:
    utterances = [
        SimpleNamespace(channel=0, t_start_ms=0, t_end_ms=3_500),
        SimpleNamespace(channel=1, t_start_ms=0, t_end_ms=3_500),
    ]

    windows = build_audio_windows(
        utterances,  # type: ignore[arg-type]
        duration_ms=10_000,
        max_window_ms=4_000,
        min_window_ms=1_000,
        max_windows=720,
    )

    assert {(window.channel, window.t_start_ms, window.t_end_ms) for window in windows} == {
        (0, 0, 3_500),
        (1, 0, 3_500),
    }


class _CountingEngine(Emotion2VecEngine):
    def __init__(self, delay: float) -> None:
        super().__init__(model="m", revision="r", hub="hf", device="cpu", cpu_threads=1)
        self.loads = 0
        self.finished = asyncio.Event()
        self._delay = delay

    def _load_model(self) -> object:
        self.loads += 1
        time.sleep(self._delay)
        return object()


async def test_cancelled_waiter_does_not_discard_the_model_load() -> None:
    engine = _CountingEngine(delay=0.3)

    with pytest.raises(TimeoutError):
        async with asyncio.timeout(0.05):
            await engine._ensure_model()

    # The load keeps running in its thread and its result is cached inside the task.
    model = await engine._ensure_model()
    assert engine.loads == 1
    assert await engine._ensure_model() is model


async def test_concurrent_waiters_share_one_model_load() -> None:
    engine = _CountingEngine(delay=0.1)

    first, second = await asyncio.gather(engine._ensure_model(), engine.warmup())

    assert engine.loads == 1
    assert second >= 0.0
    assert await engine._ensure_model() is first


async def test_failed_load_is_retried_once_per_request() -> None:
    engine = _CountingEngine(delay=0.0)
    engine._load_model = lambda: (_ for _ in ()).throw(RuntimeError("hub unreachable"))  # type: ignore[method-assign]

    with pytest.raises(RuntimeError, match="hub unreachable"):
        await engine._ensure_model()

    engine._load_model = lambda: "model"  # type: ignore[method-assign]
    assert await engine._ensure_model() == "model"


def test_empty_windows_fail_fast_with_terminal_persian_error() -> None:
    with pytest.raises(ProviderError) as caught:
        ensure_sentiment_windows([])

    assert caught.value.code == "emotion_no_windows"
    assert caught.value.retryable is False
    assert "تحلیل لحن" in caught.value.detail


def test_voice_profile_contains_real_timeline_and_party_trajectory() -> None:
    windows = [
        AudioWindow(channel=0, t_start_ms=0, t_end_ms=4_000),
        AudioWindow(channel=0, t_start_ms=4_000, t_end_ms=8_000),
        AudioWindow(channel=1, t_start_ms=0, t_end_ms=4_000),
    ]
    predictions = [
        EmotionPrediction(
            label="angry",
            score=0.9,
            valence=0.05,
            probabilities={"angry": 0.9, "sad": 0.05, "neutral": 0.05},
        ),
        EmotionPrediction(
            label="happy",
            score=0.8,
            valence=0.9,
            probabilities={"happy": 0.8, "satisfied": 0.1, "neutral": 0.1},
        ),
        EmotionPrediction(
            label="neutral",
            score=0.8,
            valence=0.5,
            probabilities={"neutral": 0.8, "happy": 0.1, "sad": 0.1},
        ),
    ]

    profile = build_voice_profile(windows, predictions)

    assert profile is not None
    assert profile.caller.trajectory == "improved"
    assert len(profile.caller.timeline) == 2
    assert profile.agent is not None
    assert profile.agent.overall.label == "neutral"


def test_text_update_preserves_existing_voice_profile() -> None:
    voice = {"caller": {"trajectory": "stable"}, "agent": None}
    text = {"caller": {"trajectory": "improved"}, "agent": None}

    merged = merge_sentiment_profile(
        {"voice": voice, "voice_model": "iic/emotion2vec_plus_base"},
        text=text,
    )

    assert merged["voice"] == voice
    assert merged["text"] == text
    assert merged["voice_model"] == "iic/emotion2vec_plus_base"


def test_api_accepts_voice_profile_before_text_analysis_finishes() -> None:
    out = InsightsOut(
        sentiment_profile={
            "voice": {
                "caller": {
                    "start": {"label": "neutral", "score": 0.8},
                    "end": {"label": "happy", "score": 0.7},
                    "overall": {"label": "satisfied", "score": 0.6},
                    "timeline": [
                        {
                            "t_start_ms": 0,
                            "t_end_ms": 3000,
                            "label": "neutral",
                            "score": 0.8,
                            "valence": 0.5,
                        }
                    ],
                },
                "agent": None,
            },
            "voice_model": "iic/emotion2vec_plus_base",
        }
    )

    assert out.sentiment_profile is not None
    assert out.sentiment_profile.text is None
    assert out.sentiment_profile.voice is not None
    assert out.sentiment_profile.voice.caller.timeline[0].valence == 0.5
