"""
Offline speech-to-text using faster-whisper.
Model weights are downloaded once (from Hugging Face) the first time you run
this, then cached locally at ~/.cache/huggingface — after that it's 100%
offline. If you need a fully airgapped setup from the start, pre-download
the model on another machine and point WHISPER_MODEL_SIZE at the local path.
"""

from faster_whisper import WhisperModel
import numpy as np

import config


class Transcriber:
    def __init__(self):
        print(f"Loading Whisper model '{config.WHISPER_MODEL_SIZE}' "
              f"({config.WHISPER_DEVICE}/{config.WHISPER_COMPUTE_TYPE})...")
        self.model = WhisperModel(
            config.WHISPER_MODEL_SIZE,
            device=config.WHISPER_DEVICE,
            compute_type=config.WHISPER_COMPUTE_TYPE,
        )
        print("Whisper model ready.")

    def transcribe(self, audio: np.ndarray) -> str:
        if audio.size == 0:
            return ""

        segments, _info = self.model.transcribe(
            audio,
            language="en",
            beam_size=5,
            vad_filter=True,          # extra internal VAD pass to strip silence
            condition_on_previous_text=False,
        )
        text = " ".join(seg.text.strip() for seg in segments)
        return text.strip()
