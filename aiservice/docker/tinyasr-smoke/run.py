"""Run the existing native smoke CLI against the installed lab manifest."""

import json
import sys
from pathlib import Path

from asr_service.services.tinyasr_smoke import main

manifest = json.loads(Path(__file__).with_name("manifest.json").read_text())
model, vad = (item["payload"] for item in manifest["artifacts"] if "payload" in item)
sys.argv.extend([
    "--model", f"/models/{model['filename']}", "--model-sha256", model["sha256"],
    "--vad", f"/models/{vad['filename']}", "--vad-sha256", vad["sha256"],
    "--fixture", "/fixture.wav",
])
main()
