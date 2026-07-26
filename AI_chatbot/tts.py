"""
Offline text-to-speech using pyttsx3, which wraps native OS engines:
- Windows: SAPI5
- macOS: NSSpeechSynthesizer
- Linux: espeak / espeak-ng

No audio is ever sent anywhere — this speaks directly through your speakers.

NOTE: pyttsx3's SAPI5 driver on Windows has a well-known bug where reusing
one engine instance across multiple say()/runAndWait() calls causes it to
silently stop producing audio after the first call. To avoid that, we
create a fresh engine instance for every utterance instead of reusing one.

This module also provides a background SpeechQueue so sentences can be
spoken as soon as they're ready, while the LLM is still generating the
rest of the reply — instead of waiting for the full response before any
audio plays.
"""

import queue
import threading

import pyttsx3
import config


def _build_engine():
    engine = pyttsx3.init()
    engine.setProperty("rate", config.TTS_RATE)
    engine.setProperty("volume", config.TTS_VOLUME)

    if config.TTS_VOICE_INDEX is not None:
        voices = engine.getProperty("voices")
        if 0 <= config.TTS_VOICE_INDEX < len(voices):
            engine.setProperty("voice", voices[config.TTS_VOICE_INDEX].id)

    return engine


def _speak_once(text: str):
    text = text.strip()
    if not text:
        return
    engine = _build_engine()
    engine.say(text)
    engine.runAndWait()
    try:
        engine.stop()
    except Exception:
        pass
    del engine


class Speaker:
    """Simple synchronous speaker: say(text) blocks until spoken."""

    def __init__(self):
        # kept only for list_voices()
        self._probe_engine = _build_engine()

    def list_voices(self):
        for i, v in enumerate(self._probe_engine.getProperty("voices")):
            print(f"[{i}] {v.name} ({v.id})")

    def say(self, text: str):
        _speak_once(text)


class SpeechQueue:
    """
    Background speaker: enqueue() returns immediately, sentences are spoken
    in order on a worker thread. Use this to speak sentences as they stream
    in from the LLM instead of waiting for the whole reply.
    """

    def __init__(self):
        self._q = queue.Queue()
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def _worker(self):
        while True:
            text = self._q.get()
            if text is None:
                self._q.task_done()
                continue
            try:
                _speak_once(text)
            except Exception as e:
                print(f"[TTS error: {e}]")
            self._q.task_done()

    def enqueue(self, text: str):
        text = text.strip()
        if text:
            self._q.put(text)

    def wait_until_done(self):
        self._q.join()


if __name__ == "__main__":
    Speaker().list_voices()
