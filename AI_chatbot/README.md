# Offline Voice Chatbot (Llama 3.1 + Ollama + Whisper)

A fully local, privacy-first voice assistant. Nothing leaves your machine:

- **Brain:** Llama 3.1 running through [Ollama](https://ollama.com)
- **Ears (speech-to-text):** [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (CTranslate2 Whisper)
- **Voice (text-to-speech):** `pyttsx3`, which uses your OS's built-in offline TTS engine

No API keys, no cloud calls, no internet required after the one-time model downloads. Speech starts playing sentence-by-sentence as the model generates, instead of waiting for the full reply.

---

## Features

- 🎤 Hands-free voice input with automatic silence detection (no push-to-talk)
- 🧠 Streaming responses from a local Llama 3.1 model via Ollama
- 🔊 Low-latency speech output — speaks each sentence as soon as it's ready
- 💬 Text mode (`--text`) if you'd rather type
- 🧵 Rolling conversation memory, with a spoken/typed "reset" command to clear it
- 🔒 100% offline inference — no data ever sent to a third party

---

## 1. Install Ollama and pull Llama 3.1

```bash
# Install Ollama (see https://ollama.com/download for your OS)
# macOS / Linux:
curl -fsSL https://ollama.com/install.sh | sh

# Then pull the model (≈4.7GB for the 8B model)
ollama pull llama3.1

# Start the server (if it isn't already running as a service)
ollama serve
```

> Tip: `llama3.1` defaults to the 8B parameter model. If you have a beefy
> GPU/RAM and want more capability, use `ollama pull llama3.1:70b` and set
> `OLLAMA_MODEL = "llama3.1:70b"` in `config.py`.

## 2. Python version

**Use Python 3.11 or 3.12.** Python 3.13 generally works too, but
`faster-whisper`'s backend (`ctranslate2`) can lag behind brand-new Python
releases — if you hit install or import errors on 3.13, installing 3.11/3.12
alongside it and running with that instead is the fastest fix.

On Windows, use the official installer from
[python.org](https://www.python.org/downloads/) (check "Add python.exe to
PATH" during setup) rather than a minimal distribution like MSYS2's Python,
which doesn't ship `pip` and complicates dependency installs. The `py`
launcher that comes with the python.org installer lets you target a specific
version explicitly, e.g. `py -3.11`.

## 3. System dependencies

**Linux** — you need `espeak-ng` (for TTS) and `portaudio` (for mic access):
```bash
sudo apt-get install espeak-ng portaudio19-dev python3-dev
```

**macOS** — TTS uses the built-in `NSSpeechSynthesizer`, no extra install needed.
Mic access uses PortAudio, installable via Homebrew if pip fails:
```bash
brew install portaudio
```

**Windows** — TTS uses built-in SAPI5, no extra install needed. PortAudio
ships with the `sounddevice` wheel.

## 4. Set up the environment

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

On Windows, if `python`/`pip` resolve to an unexpected interpreter, use the
launcher explicitly instead:
```powershell
py -3.11 -m pip install -r requirements.txt
```

## 5. Run it

```bash
python main.py
```

The first run downloads the Whisper model weights (cached locally afterward —
fully offline from then on). Then it's a loop:

1. 🎤 It listens until you stop talking (auto-detects silence)
2. 📝 Transcribes your speech locally with Whisper
3. 🤖 Sends it to Llama 3.1 via Ollama and streams the reply
4. 🔊 Speaks each sentence back to you as it's generated

Say **"reset"** any time to clear the conversation memory, or **"quit"** to exit.

### Other modes

```bash
python main.py --text          # type instead of using the mic
python main.py --no-speak      # voice input, but only prints replies (no TTS)
python main.py --list-devices  # see available microphones
python main.py --list-voices   # see available TTS voices, then set TTS_VOICE_INDEX in config.py
```

---

## Tuning it

Everything lives in `config.py`:

| Setting | What it does |
|---|---|
| `OLLAMA_MODEL` | Which local model to use (`llama3.1`, `llama3.1:70b`, etc.) |
| `WHISPER_MODEL_SIZE` | `tiny.en` (fastest) → `large-v3` (most accurate) |
| `WHISPER_DEVICE` | `"cpu"` or `"cuda"` if you have an NVIDIA GPU |
| `SILENCE_TIMEOUT_S` | How long to wait in silence before it stops listening |
| `SYSTEM_PROMPT` | The assistant's personality/instructions |
| `MAX_HISTORY_TURNS` | How much conversation memory it keeps |
| `TTS_RATE` | Speaking speed |
| `TTS_VOICE_INDEX` | Which installed system voice to use |

## Project structure

```
offline-voice-chatbot/
├── main.py           # entry point / CLI / conversation loop / sentence-streamed speech
├── chatbot.py         # Ollama chat client with streaming + history
├── stt.py             # faster-whisper speech-to-text
├── tts.py             # pyttsx3 text-to-speech, with a background speech queue
├── audio_io.py        # mic recording with voice-activity-detection auto-stop
├── config.py          # all tunable settings
├── requirements.txt
└── .gitignore
```

## How the pieces fit together

```
mic → audio_io.py (VAD-based recording)
    → stt.py (faster-whisper transcription)
    → chatbot.py (streams tokens from Ollama/Llama 3.1)
    → main.py (splits stream into sentences as they complete)
    → tts.py (speaks each sentence on a background thread)
```

Speech starts on the first completed sentence rather than waiting for the
whole reply, and voice mode waits for speech playback to finish before
listening again (so the mic doesn't pick up the assistant's own voice).

## Troubleshooting

- **`ModuleNotFoundError: No module named 'rich'` (or any other package)**
  → You're running a different Python interpreter than the one you installed
  packages into. Check with `where python` (Windows) / `which python3`
  (macOS/Linux), and install explicitly into that interpreter:
  `python -m pip install -r requirements.txt`.

- **`ModuleNotFoundError: No module named 'pip'`** → You're likely on a
  minimal Python distribution (e.g. MSYS2's Python on Windows) that doesn't
  ship pip. Install the standard Python from
  [python.org](https://www.python.org/downloads/) instead.

- **`ModuleNotFoundError: No module named 'pkg_resources'`** (from `webrtcvad`)
  → `setuptools>=82` removed `pkg_resources` entirely. This is already pinned
  in `requirements.txt` (`setuptools<82`) — just re-run
  `pip install -r requirements.txt`.

- **"Could not reach Ollama"** → make sure `ollama serve` is running (or the
  Ollama desktop app is open), and that nothing else is bound to port 11434.

- **No audio input detected** → run `python main.py --list-devices` and check
  your OS microphone permissions for the terminal/Python.

- **Garbled or missing error messages on Windows** → the default console
  codepage can't render some characters, which can hide real errors. `main.py`
  already forces UTF-8 output on Windows, but if you still see a truncated
  error, run `set PYTHONIOENCODING=utf-8` before launching.

- **Robotic or wrong-language TTS voice** → run `python main.py --list-voices`
  and set `TTS_VOICE_INDEX` in `config.py` to the one you want.

- **TTS is silent sometimes** → this was a known bug with reusing one
  `pyttsx3` engine instance across calls on Windows; `tts.py` now creates a
  fresh engine per sentence to avoid it. If you still hit silence, check your
  system's default audio output device.

- **Slow responses** → try a smaller Whisper model (`tiny.en`), a smaller
  Llama variant, or enable GPU (`WHISPER_DEVICE = "cuda"`) if you have one.

## License

Add a license of your choice (e.g. MIT) before publishing if you want others
to be able to reuse this freely.
