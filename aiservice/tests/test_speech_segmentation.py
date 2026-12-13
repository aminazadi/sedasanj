import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from asr_service.infrastructure.ninerouter import NineRouterEmptyTranscriptionError
from asr_service.services.speech_segmentation import (
    SpeechRegion,
    _ChunkDiarization,
    _read_chunk,
    _speaker_centroid,
    _stitch_chunks,
    normalize_transcription,
    vad_regions,
)


class SpeechSegmentationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "speech.wav"
        sample_rate = 16000
        audio = np.zeros(sample_rate * 4, dtype=np.float32)
        tone = 0.25 * np.sin(2 * np.pi * 220 * np.arange(sample_rate) / sample_rate)
        audio[:sample_rate] = tone
        audio[sample_rate * 2 : sample_rate * 3] = tone
        sf.write(self.path, audio, sample_rate)

    def tearDown(self):
        self.temp.cleanup()

    def test_vad_separates_speech_around_long_silence(self):
        regions = vad_regions(self.path, min_seconds=0.2, padding_seconds=0.05)
        self.assertEqual(len(regions), 2)
        self.assertLess(regions[0].end, regions[1].start)

    def test_text_only_result_is_recovered_as_timestamped_turns(self):
        calls = []

        def decode(path):
            calls.append(path)
            return {"text": "سلام", "segments": [], "duration": 1.0}

        result = normalize_transcription(
            self.path,
            {"text": "متن یکپارچه", "segments": [], "duration": 4.0},
            decode,
            ensure_timestamps=True,
            diarize=False,
            min_seconds=0.2,
            padding_seconds=0.05,
        )

        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result["segments"]), 2)
        self.assertTrue(all(row["timestamp_source"] == "vad_window" for row in result["segments"]))
        self.assertTrue(all(row["end"] > row["start"] for row in result["segments"]))

    def test_long_full_duration_segment_is_recovered_from_vad(self):
        sample_rate = 16000
        path = Path(self.temp.name) / "long-speech.wav"
        audio = np.zeros(sample_rate * 10, dtype=np.float32)
        tone = 0.25 * np.sin(2 * np.pi * 220 * np.arange(sample_rate) / sample_rate)
        audio[:sample_rate] = tone
        audio[sample_rate * 5 : sample_rate * 6] = tone
        sf.write(path, audio, sample_rate)

        def decode(_path):
            return {"text": "بخش", "segments": [], "duration": 1.0}

        result = normalize_transcription(
            path,
            {
                "text": "متن ساختگی",
                "segments": [{"text": "متن ساختگی", "start": 0.0, "end": 10.0}],
                "duration": 10.0,
            },
            decode,
            ensure_timestamps=True,
            diarize=False,
            min_seconds=0.2,
            padding_seconds=0.05,
        )

        self.assertEqual(len(result["segments"]), 2)
        self.assertTrue(all(row["timestamp_source"] == "vad_window" for row in result["segments"]))

    def test_empty_provider_region_does_not_discard_other_speech_regions(self):
        calls = 0

        def decode(_path):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise NineRouterEmptyTranscriptionError("empty", retryable=False)
            return {"text": "بخش دوم", "segments": [], "duration": 1.0}

        result = normalize_transcription(
            self.path,
            {"text": "", "segments": [], "duration": 4.0},
            decode,
            ensure_timestamps=True,
            diarize=False,
            min_seconds=0.2,
            padding_seconds=0.05,
        )

        self.assertEqual(result["text"], "بخش دوم")
        self.assertEqual(len(result["segments"]), 1)

    def test_read_chunk_returns_only_the_requested_window(self):
        sample_rate = 8000
        audio = np.arange(sample_rate * 4, dtype=np.float32) / (sample_rate * 4)
        path = Path(self.temp.name) / "eight-khz.wav"
        sf.write(path, audio, sample_rate)

        with sf.SoundFile(path) as source:
            chunk = _read_chunk(source, 1.0, 3.0, 16000)

        self.assertEqual(len(chunk), 32000)
        self.assertAlmostEqual(float(chunk[0]), float(audio[sample_rate]), places=5)

    def test_stitch_drops_overlap_duplicates_and_merges_the_same_speaker(self):
        chunks = [
            _ChunkDiarization(
                start=0.0,
                end=310.0,
                regions=[SpeechRegion(0.0, 305.0, 0), SpeechRegion(305.0, 310.0, 0)],
            ),
            _ChunkDiarization(
                start=300.0,
                end=610.0,
                regions=[SpeechRegion(300.0, 307.0, 0), SpeechRegion(307.0, 400.0, 1)],
            ),
        ]

        regions = _stitch_chunks(
            chunks, overlap=10.0, duration=610.0, min_seconds=0.3, padding_seconds=0.0
        )

        self.assertEqual([(row.start, row.end, row.speaker) for row in regions],
                         [(0.0, 305.0, 0), (307.0, 400.0, 1)])

    def test_speaker_centroid_caps_the_embedded_audio(self):
        accepted = []

        class FakeStream:
            def accept_waveform(self, sample_rate, samples):
                accepted.append(len(samples))

            def input_finished(self):
                pass

        class FakeExtractor:
            def create_stream(self):
                return FakeStream()

            def is_ready(self, _stream):
                return True

            def compute(self, _stream):
                return np.asarray([1.0, 0.0], dtype=np.float32)

        centroid = _speaker_centroid(
            FakeExtractor(), np.zeros(16000 * 60, dtype=np.float32), 16000,
            [(0.0, 15.0), (20.0, 35.0)],
        )

        self.assertIsNotNone(centroid)
        self.assertEqual(sum(accepted), int(20.0 * 16000))


if __name__ == "__main__":
    unittest.main()
