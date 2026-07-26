"""
Central configuration for the offline voice chatbot.
Tweak these values to change models, voice behavior, and personality.
"""

# ---------------------------------------------------------------------------
# LLM (Ollama) settings
# ---------------------------------------------------------------------------
OLLAMA_MODEL = "llama3.1"          # must already be pulled: `ollama pull llama3.1`
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_TEMPERATURE = 0.7
OLLAMA_NUM_CTX = 4096              # context window tokens kept in memory
OLLAMA_KEEP_ALIVE = "30m"          # keep model loaded in RAM between turns

SYSTEM_PROMPT = (
    "You are a helpful, concise voice assistant running fully offline. "
    "Keep answers conversational and reasonably short since they will be "
    "spoken aloud — avoid long lists, markdown, or code unless explicitly asked. "
    "If asked for code or something visual, say you can show it in text form."
)

# ---------------------------------------------------------------------------
# Speech-to-Text (faster-whisper) settings
# ---------------------------------------------------------------------------
WHISPER_MODEL_SIZE = "base.en"     # tiny.en / base.en / small.en / medium.en / large-v3
WHISPER_DEVICE = "cpu"             # "cuda" if you have an NVIDIA GPU + CUDA installed
WHISPER_COMPUTE_TYPE = "int8"      # int8 = fastest on CPU; use "float16" on GPU

# ---------------------------------------------------------------------------
# Audio recording settings
# ---------------------------------------------------------------------------
SAMPLE_RATE = 16000                 # required by whisper
CHANNELS = 1
FRAME_DURATION_MS = 30              # VAD frame size (10, 20, or 30 ms)
SILENCE_TIMEOUT_S = 1.2             # stop recording after this much silence
MAX_RECORD_SECONDS = 30             # hard cap per utterance
VAD_AGGRESSIVENESS = 2              # 0 (least aggressive) - 3 (most aggressive)

# ---------------------------------------------------------------------------
# Text-to-Speech settings
# ---------------------------------------------------------------------------
TTS_RATE = 175                      # words per minute
TTS_VOLUME = 1.0                    # 0.0 - 1.0
TTS_VOICE_INDEX = None              # None = system default; set an int to pick a specific voice

# ---------------------------------------------------------------------------
# Conversation settings
# ---------------------------------------------------------------------------
MAX_HISTORY_TURNS = 12              # how many past user/assistant turn-pairs to keep
WAKE_WORD = None                    # e.g. "hey computer" — None disables wake-word gating
