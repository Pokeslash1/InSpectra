"""
Offline Voice Chatbot — Llama 3.1 (via Ollama) + faster-whisper (STT) + pyttsx3 (TTS)

Everything runs locally. No audio, text, or data ever leaves your machine.

Usage:
    python main.py                 # voice mode (default)
    python main.py --text          # type instead of speak (LLM + TTS still local)
    python main.py --no-speak      # voice input, but replies printed only (no TTS)
    python main.py --list-devices  # show audio input devices
    python main.py --list-voices   # show available TTS voices

In-session commands (type or say them):
    "reset"   — clear conversation memory
    "quit" / "exit" / "stop"  — end the session
"""

import argparse
import sys

# On Windows, the default console codepage (cp1252/cp437) can't encode some
# characters, which silently swallows real error messages. Force UTF-8 so
# tracebacks and output always display correctly.
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from rich.console import Console
from rich.markdown import Markdown

import config

console = Console()

EXIT_WORDS = {"quit", "exit", "stop", "goodbye", "bye"}
RESET_WORDS = {"reset", "clear history", "clear memory", "forget everything"}

SENTENCE_ENDERS = ".!?\n"


def stream_reply_and_speak(bot, user_text, speak_enqueue_fn):
    """
    Streams the model's reply to the console token-by-token, and pushes
    each complete sentence to speak_enqueue_fn as soon as it's finished —
    so speech starts well before the full reply has been generated.
    Returns the full reply text.
    """
    buffer = ""
    full_reply = []

    for chunk in bot.ask_stream(user_text):
        console.print(chunk, end="")
        full_reply.append(chunk)
        buffer += chunk

        while True:
            cut = -1
            for i, ch in enumerate(buffer):
                if ch in SENTENCE_ENDERS:
                    cut = i
                    break
            if cut == -1:
                break
            sentence, buffer = buffer[:cut + 1], buffer[cut + 1:]
            speak_enqueue_fn(sentence)

    if buffer.strip():
        speak_enqueue_fn(buffer)

    console.print()
    return "".join(full_reply)


def run_text_mode(bot, speak_fn):
    console.print("[bold cyan]Offline Chatbot — text mode[/bold cyan] "
                   "(type 'quit' to exit, 'reset' to clear memory)\n")
    while True:
        try:
            user_text = console.input("[bold green]You:[/bold green] ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not user_text:
            continue
        if user_text.lower() in EXIT_WORDS:
            break
        if user_text.lower() in RESET_WORDS:
            bot.reset()
            console.print("[yellow]— memory cleared —[/yellow]\n")
            continue

        console.print("[bold magenta]Assistant:[/bold magenta] ", end="")
        stream_reply_and_speak(bot, user_text, speak_fn)
        console.print()


def run_voice_mode(bot, recorder, transcriber, speak_fn, speech_queue=None):
    console.print("[bold cyan]Offline Voice Chatbot[/bold cyan] "
                   "— say 'quit' to exit, 'reset' to clear memory\n")

    def wait_for_speech():
        # Avoid recording the assistant's own voice as the next "user" utterance.
        if speech_queue is not None:
            speech_queue.wait_until_done()

    while True:
        wait_for_speech()
        try:
            audio = recorder.record_utterance()
        except KeyboardInterrupt:
            break

        if audio.size == 0:
            continue

        user_text = transcriber.transcribe(audio)
        if not user_text:
            console.print("[dim](didn't catch that — try again)[/dim]")
            continue

        console.print(f"[bold green]You said:[/bold green] {user_text}")

        lowered = user_text.lower().strip(".! ")
        if lowered in EXIT_WORDS:
            speak_fn("Goodbye!")
            wait_for_speech()
            break
        if lowered in RESET_WORDS:
            bot.reset()
            console.print("[yellow]— memory cleared —[/yellow]\n")
            speak_fn("Memory cleared.")
            continue

        console.print("[bold magenta]Assistant:[/bold magenta] ", end="")
        stream_reply_and_speak(bot, user_text, speak_fn)
        console.print()


def main():
    parser = argparse.ArgumentParser(description="Fully offline voice chatbot (Llama 3.1 + Whisper + TTS)")
    parser.add_argument("--text", action="store_true", help="Use typed input instead of the microphone")
    parser.add_argument("--no-speak", action="store_true", help="Disable spoken replies (text output only)")
    parser.add_argument("--list-devices", action="store_true", help="List audio input devices and exit")
    parser.add_argument("--list-voices", action="store_true", help="List available TTS voices and exit")
    args = parser.parse_args()

    if args.list_devices:
        from audio_io import list_input_devices
        list_input_devices()
        return

    if args.list_voices:
        from tts import Speaker
        Speaker().list_voices()
        return

    # Lazy imports so --list-devices / --list-voices don't pay startup cost
    from chatbot import Chatbot
    console.print("[dim]Connecting to Ollama and checking model availability...[/dim]")
    try:
        bot = Chatbot()
    except RuntimeError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)

    speech_queue = None
    if args.no_speak:
        speak_fn = lambda text: None
    else:
        from tts import SpeechQueue
        speech_queue = SpeechQueue()
        speak_fn = speech_queue.enqueue

    if args.text:
        run_text_mode(bot, speak_fn)
    else:
        from audio_io import Recorder
        from stt import Transcriber
        recorder = Recorder()
        transcriber = Transcriber()
        run_voice_mode(bot, recorder, transcriber, speak_fn, speech_queue)

    if speech_queue is not None:
        speech_queue.wait_until_done()

    console.print("[bold cyan]Session ended.[/bold cyan]")


if __name__ == "__main__":
    main()
