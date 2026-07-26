"""
Wraps the local Ollama server to hold a running conversation with
Llama 3.1, with streaming token output and bounded history.
"""

import ollama
import config


class Chatbot:
    def __init__(self):
        self.client = ollama.Client(host=config.OLLAMA_HOST)
        self.history = [{"role": "system", "content": config.SYSTEM_PROMPT}]
        self._ensure_model_available()

    def _ensure_model_available(self):
        try:
            local_models = [m["model"] for m in self.client.list().get("models", [])]
        except Exception as e:
            raise RuntimeError(
                "Could not reach Ollama. Is it installed and running? "
                "Start it with `ollama serve` (or open the Ollama app)."
            ) from e

        wanted = config.OLLAMA_MODEL
        if not any(m == wanted or m.startswith(wanted + ":") for m in local_models):
            print(f"Model '{wanted}' not found locally. Pulling it now "
                  f"(one-time download, then fully offline)...")
            for progress in self.client.pull(wanted, stream=True):
                status = progress.get("status", "")
                print(f"\r{status}", end="", flush=True)
            print()

    def _trim_history(self):
        # keep system prompt + last N turn-pairs
        max_msgs = 1 + config.MAX_HISTORY_TURNS * 2
        if len(self.history) > max_msgs:
            self.history = [self.history[0]] + self.history[-(max_msgs - 1):]

    def ask_stream(self, user_text: str):
        """
        Sends user_text to the model and yields response text chunks as
        they stream in. Also updates conversation history in place.
        """
        self.history.append({"role": "user", "content": user_text})
        self._trim_history()

        full_reply = []
        stream = self.client.chat(
            model=config.OLLAMA_MODEL,
            messages=self.history,
            stream=True,
            options={
                "temperature": config.OLLAMA_TEMPERATURE,
                "num_ctx": config.OLLAMA_NUM_CTX,
            },
            keep_alive=config.OLLAMA_KEEP_ALIVE,
        )
        for chunk in stream:
            piece = chunk.get("message", {}).get("content", "")
            if piece:
                full_reply.append(piece)
                yield piece

        self.history.append({"role": "assistant", "content": "".join(full_reply)})

    def ask(self, user_text: str) -> str:
        return "".join(self.ask_stream(user_text))

    def reset(self):
        self.history = [{"role": "system", "content": config.SYSTEM_PROMPT}]
