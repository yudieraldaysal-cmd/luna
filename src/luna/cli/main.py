from luna.app.voice_loop import VoiceLoop
from luna.domain.router import Router
from luna.voice.energy_vad import EnergyVAD
from luna.voice.kokoro_tts import KokoroTTS
from luna.voice.wake_whisper import WhisperWakeWord
from luna.voice.whisper_stt import WhisperSTT


def main() -> int:
    try:
        loop = VoiceLoop(
            vad=EnergyVAD(),
            stt=WhisperSTT(),
            tts=KokoroTTS(),
            wake_word=WhisperWakeWord(),
            router=Router(),
        )
        loop.run()
    except KeyboardInterrupt:
        print("\nLuna stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())