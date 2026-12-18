"""Luna CLI entry point."""

import argparse
import sys

from luna.app.voice_loop import VoiceLoop
from luna.config import LLM_CONTEXT_TOKENS, LLM_HISTORY_TURNS, LLM_MODEL_PATH
from luna.domain.conversation import ConversationHistory
from luna.domain.router import Router
from luna.tools.executor import Executor
from luna.voice.energy_vad import EnergyVAD
from luna.voice.kokoro_tts import KokoroTTS
from luna.voice.wake_whisper import WhisperWakeWord
from luna.voice.whisper_stt import WhisperSTT


def build_voice_loop() -> VoiceLoop:
    """Build VoiceLoop with all dependencies."""
    model = None
    history = None
    try:
        from luna.llm.llama_cpp_model import LlamaCppModel
        model = LlamaCppModel.load(LLM_MODEL_PATH, n_ctx=LLM_CONTEXT_TOKENS)
        if model:
            history = ConversationHistory(LLM_HISTORY_TURNS)
    except Exception as e:
        print(f"[cli] Local model not loaded: {e}")

    return VoiceLoop(
        vad=EnergyVAD(),
        stt=WhisperSTT(),
        tts=KokoroTTS(),
        wake_word=WhisperWakeWord(),
        router=Router(),
        executor=Executor(),
        model=model,
        history=history,
    )


def run_voice() -> int:
    """Run voice interaction loop."""
    try:
        loop = build_voice_loop()
        loop.run()
    except KeyboardInterrupt:
        print("\nLuna stopped.")
    return 0


def run_serve(args: argparse.Namespace) -> int:
    """Run web server."""
    import uvicorn
    from luna.api.server import app

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Luna - Personal AI Assistant")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Voice command (default)
    voice_parser = subparsers.add_parser("voice", help="Run voice interaction (default)")
    voice_parser.set_defaults(func=run_voice)

    # Serve command
    serve_parser = subparsers.add_parser("serve", help="Run web server")
    serve_parser.add_argument("--host", default="0.0.0.0", help="Host to bind")
    serve_parser.add_argument("--port", type=int, default=8080, help="Port to bind")
    serve_parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    serve_parser.set_defaults(func=run_serve)

    # Default to voice if no command
    if len(sys.argv) == 1:
        return run_voice()

    args = parser.parse_args()
    if hasattr(args, "func"):
        return args.func(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
