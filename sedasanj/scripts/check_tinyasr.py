"""Check the actual worker import path, native ABI, WAV reader and pinned model offline."""

from worker_asr.engine import _import_asr_service


def main() -> None:
    try:
        _import_asr_service()
        import soundfile
        from asr_service.domain.catalog import TINYASR_EN_FA_ID
        from asr_service.services import inference

        soundfile.available_formats()
        inference._load(TINYASR_EN_FA_ID, None)
    except Exception as exc:
        raise RuntimeError(
            "ASR-TINYASR-0001: rebuild worker-asr with the matching aiservice and model bundle"
        ) from exc
    print(f"{TINYASR_EN_FA_ID} ready")


if __name__ == "__main__":
    main()
