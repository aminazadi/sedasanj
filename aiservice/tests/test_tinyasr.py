from types import SimpleNamespace

import gzip

import numpy as np
import pytest

from asr_service.services import tinyasr, tinyasr_smoke


def test_model_bytes_decompresses_gzip(tmp_path):
    path = tmp_path / "model.tzf.gz"
    path.write_bytes(gzip.compress(b"TZF3recognizer"))
    assert tinyasr._model_bytes(path) == b"TZF3recognizer"


def test_model_bytes_keeps_raw_artifact(tmp_path):
    path = tmp_path / "model.tzf"
    path.write_bytes(b"TZF7recognizer")
    assert tinyasr._model_bytes(path) == b"TZF7recognizer"


def test_piece_segment_joins_words_and_keeps_timing():
    piece = [
        {"text": "سلام", "start": 0.5, "end": 1.0},
        {"text": "دنیا", "start": 1.2, "end": 1.8},
    ]
    assert tinyasr._piece_segment(piece) == {"text": "سلام دنیا", "start": 0.5, "end": 1.8}


def test_piece_segment_skips_empty_piece():
    assert tinyasr._piece_segment([{"text": " ", "start": 0.0, "end": 0.2}]) is None


class FakeLib:
    def __init__(self, pieces):
        self.pieces = [piece.encode("utf-8") for piece in pieces] + [None]
        self.freed = []
        self.threads = None

    def tinyasr_load(self, asr, asr_len, vad, vad_len, error, error_len):
        return 123

    def tinyasr_set_threads(self, handle, threads):
        self.threads = threads

    def tinyasr_free(self, handle):
        self.freed.append(handle)

    def tinyasr_file_new(self, handle, pointer, length, langs, beam):
        return 456

    def tinyasr_file_next(self, handle):
        return self.pieces.pop(0)

    def tinyasr_file_free(self, handle):
        pass


def _model(monkeypatch, tmp_path, pieces):
    (tmp_path / "m.tzf").write_bytes(b"TZF3")
    vad = tmp_path / "silero_vad.onnx"
    vad.write_bytes(b"vad")
    fake = FakeLib(pieces)
    monkeypatch.setattr(tinyasr, "_library", SimpleNamespace(lib=fake))
    return tinyasr.TinyAsrModel(tmp_path, vad, threads=2), fake


def test_model_decodes_engine_pieces(monkeypatch, tmp_path):
    piece = '[{"text": "سلام", "start": 0, "end": 1}]'
    model, fake = _model(monkeypatch, tmp_path, [piece])
    assert model.segments(np.zeros(16000, dtype=np.float32)) == [
        {"text": "سلام", "start": 0.0, "end": 1.0}
    ]
    assert fake.threads == 2
    model.close()
    assert fake.freed == [123]


def test_model_preserves_native_word_timing_on_request(monkeypatch, tmp_path):
    piece = '[{"text":"سلام","start":0.25,"end":0.45},{"text":"دنیا","start":0.6,"end":0.9}]'
    model, _ = _model(monkeypatch, tmp_path, [piece])
    assert model.segments(np.zeros(16000, dtype=np.float32), include_words=True) == [
        {
            "text": "سلام دنیا",
            "start": 0.25,
            "end": 0.9,
            "words": [
                {"text": "سلام", "start": 0.25, "end": 0.45},
                {"text": "دنیا", "start": 0.6, "end": 0.9},
            ],
        }
    ]


@pytest.mark.parametrize("times", ['"start":0', '"start":1,"end":0', '"start":0,"end":Infinity'])
def test_model_rejects_invalid_word_timing(monkeypatch, tmp_path, times):
    model, _ = _model(monkeypatch, tmp_path, ['[{"text":"سلام",' + times + "}]"])
    with pytest.raises(tinyasr.TinyAsrError, match="tinyasr_invalid_word_timing"):
        model.segments(np.zeros(16000, dtype=np.float32), include_words=True)


def test_model_requires_a_recognizer(monkeypatch, tmp_path):
    vad = tmp_path / "silero_vad.onnx"
    vad.write_bytes(b"vad")
    monkeypatch.setattr(tinyasr, "_library", SimpleNamespace(lib=FakeLib([])))
    with pytest.raises(tinyasr.TinyAsrError, match=r"no \.tzf"):
        tinyasr.TinyAsrModel(tmp_path, vad)


def test_smoke_verifies_artifact_and_reads_bounded_pcm(tmp_path):
    artifact = tmp_path / "recognizer.tzf.gz"
    artifact.write_bytes(b"abc")
    digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    tinyasr_smoke.verify_artifact(artifact, digest)
    artifact.write_bytes(b"changed")
    with pytest.raises(ValueError, match="tinyasr_checksum_mismatch"):
        tinyasr_smoke.verify_artifact(artifact, digest)
    fixture = tmp_path / "fixture.wav"
    with tinyasr_smoke.wave.open(str(fixture), "wb") as target:
        target.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        target.writeframes(b"\x00\x80\x00\x00\xff\x7f")
    np.testing.assert_array_equal(tinyasr_smoke.read_fixture(fixture), [-1, 0, 32767 / 32768])
    fixture.write_bytes(fixture.read_bytes()[:-1])
    with pytest.raises(ValueError, match="tinyasr_fixture_format"):
        tinyasr_smoke.read_fixture(fixture)


def test_model_requires_silero_vad(monkeypatch, tmp_path):
    (tmp_path / "m.tzf").write_bytes(b"TZF3")
    monkeypatch.setattr(tinyasr, "_library", SimpleNamespace(lib=FakeLib([])))
    with pytest.raises(tinyasr.TinyAsrError, match="silero-vad"):
        tinyasr.TinyAsrModel(tmp_path, tmp_path / "missing.onnx")
