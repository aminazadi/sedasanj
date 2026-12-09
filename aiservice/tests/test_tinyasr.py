from types import SimpleNamespace

import gzip

import numpy as np
import pytest

from asr_service.services import tinyasr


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


def test_model_requires_a_recognizer(monkeypatch, tmp_path):
    vad = tmp_path / "silero_vad.onnx"
    vad.write_bytes(b"vad")
    monkeypatch.setattr(tinyasr, "_library", SimpleNamespace(lib=FakeLib([])))
    with pytest.raises(tinyasr.TinyAsrError, match=r"no \.tzf"):
        tinyasr.TinyAsrModel(tmp_path, vad)


def test_model_requires_silero_vad(monkeypatch, tmp_path):
    (tmp_path / "m.tzf").write_bytes(b"TZF3")
    monkeypatch.setattr(tinyasr, "_library", SimpleNamespace(lib=FakeLib([])))
    with pytest.raises(tinyasr.TinyAsrError, match="silero-vad"):
        tinyasr.TinyAsrModel(tmp_path, tmp_path / "missing.onnx")
