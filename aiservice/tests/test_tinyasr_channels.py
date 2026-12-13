import wave

from asr_service.domain.catalog import TINYASR_EN_FA_ID
from asr_service.services.channelized_asr import transcribe_channels
from asr_service.services.inference import NoSpeechDetectedError


def test_tinyasr_keeps_speech_on_the_other_channel(tmp_path):
    path = tmp_path / "stereo.wav"
    with wave.open(str(path), "wb") as audio:
        audio.setparams((2, 2, 8000, 0, "NONE", "not compressed"))
        audio.writeframes(b"\x01\x00\x02\x00" * 8000)

    def decode(mono):
        if mono.stem == "ch1":
            raise NoSpeechDetectedError("No speech")
        word = {"start": 0.2, "end": 0.6, "text": "سلام"}
        return {"segments": [{**word, "words": [word]}]}

    result = transcribe_channels(
        path, decode, mode="channelized_call", model=TINYASR_EN_FA_ID, pipeline="test"
    )
    assert result["warnings"] == [{"code": "asr_no_speech", "track_id": "ch1"}]
    segment, = result["segments"]
    assert segment["track_id"] == "ch2"
    assert segment["speaker_id"] is None
    assert segment["words"] == [{"text": "سلام", "start_ms": 200, "end_ms": 600}]
