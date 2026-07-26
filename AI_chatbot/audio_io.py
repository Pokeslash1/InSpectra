"""
Microphone recording with automatic silence-detection cutoff (VAD),
so the user doesn't have to press a key to stop talking.
"""

import collections
import sys
import numpy as np
import sounddevice as sd
import webrtcvad

import config


class Recorder:
    def __init__(self):
        self.vad = webrtcvad.Vad(config.VAD_AGGRESSIVENESS)
        self.sample_rate = config.SAMPLE_RATE
        self.frame_samples = int(self.sample_rate * config.FRAME_DURATION_MS / 1000)

    def _is_speech(self, frame_bytes: bytes) -> bool:
        return self.vad.is_speech(frame_bytes, self.sample_rate)

    def record_utterance(self) -> np.ndarray:
        """
        Records from the default microphone until the user stops talking
        (silence for SILENCE_TIMEOUT_S) or MAX_RECORD_SECONDS is hit.
        Returns float32 mono PCM audio at config.SAMPLE_RATE.
        """
        print("Listening... (speak now)")

        frames = []
        silence_frames_needed = int(
            config.SILENCE_TIMEOUT_S * 1000 / config.FRAME_DURATION_MS
        )
        max_frames = int(
            config.MAX_RECORD_SECONDS * 1000 / config.FRAME_DURATION_MS
        )

        silence_run = 0
        triggered = False  # becomes True once we detect the user has started speaking
        ring_buffer = collections.deque(maxlen=silence_frames_needed)

        stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=config.CHANNELS,
            dtype="int16",
            blocksize=self.frame_samples,
        )

        with stream:
            for _ in range(max_frames):
                block, _ = stream.read(self.frame_samples)
                frame_bytes = block.tobytes()

                speech = self._is_speech(frame_bytes)
                frames.append(block.copy())

                if not triggered:
                    if speech:
                        triggered = True
                        silence_run = 0
                    continue

                if speech:
                    silence_run = 0
                else:
                    silence_run += 1
                    if silence_run >= silence_frames_needed:
                        break

        if not frames:
            return np.array([], dtype=np.float32)

        audio = np.concatenate(frames, axis=0).flatten().astype(np.float32) / 32768.0
        print("Done listening.")
        return audio


def list_input_devices():
    print(sd.query_devices())


if __name__ == "__main__":
    list_input_devices()
