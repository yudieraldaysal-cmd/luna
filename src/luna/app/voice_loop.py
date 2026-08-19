import numpy as np

from luna import config
from luna.domain.router import Router
from luna.domain.stt import STT, Transcription
from luna.domain.tts import TTS
from luna.domain.vad import VAD
from luna.domain.wake_word import VoiceInput, WakeWordEngine, WakeWordResult, WakeWordType


class VoiceLoop:
    """End-to-end voice interaction state machine (WAIT / RECAPTURE)."""

    def __init__(
        self,
        vad: VAD,
        stt: STT,
        tts: TTS,
        wake_word: WakeWordEngine,
        router: Router,
        prompt: str = config.PROMPT_TEXT,
    ) -> None:
        self._vad = vad
        self._stt = stt
        self._tts = tts
        self._wake_word = wake_word
        self._router = router
        self._prompt = prompt

    def run(self) -> None:
        while True:
            self._wait_cycle()

    def _wait_cycle(self) -> None:
        voice_input, result = self._capture()
        if result.type is WakeWordType.REMOVED:
            print("Nothing relevant heard; Luna keeps waiting.")
            return
        if result.type is WakeWordType.ACTIVATION_ONLY:
            print(f'Speaking activation prompt: "{self._prompt}"')
            self._tts.speak(self._prompt)
            self._recapture_cycle()
            return
        self._respond(voice_input.remaining_text)

    def _recapture_cycle(self) -> None:
        voice_input, result = self._capture()
        if result.type is WakeWordType.ACTIVATION_ONLY:
            print("Wake word repeated while listening; prompting again.")
            self._tts.speak(self._prompt)
            self._recapture_cycle()
            return
        text = result.remaining_text if result.wake_word_detected else voice_input.transcript
        self._respond(text)

    def _capture(self) -> tuple[VoiceInput, WakeWordResult]:
        print("Luna is listening...")
        audio = self._vad.listen()
        if audio.size == 0:
            return self._as_input(audio, Transcription("", 0.0), WakeWordResult(WakeWordType.REMOVED))
        transcription = self._stt.transcribe(audio)
        print(f"Transcript: {transcription.text!r}")
        result = self._wake_word.analyze(
            transcription.text,
            confidence=transcription.confidence,
        )
        return self._as_input(audio, transcription, result), result

    @staticmethod
    def _as_input(audio: np.ndarray, transcription: Transcription, result: WakeWordResult) -> VoiceInput:
        return VoiceInput(
            raw_audio=audio,
            transcript=transcription.text,
            wake_word_detected=result.wake_word_detected,
            remaining_text=result.remaining_text,
        )

    def _respond(self, text: str) -> None:
        response = self._router.respond(text)
        print(f"[{response.intent.value}] {response.text}")
        self._tts.speak(response.text)