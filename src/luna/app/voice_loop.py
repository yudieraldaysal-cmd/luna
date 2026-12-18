"""Voice interaction state machine (CLI).

The loop only owns audio: VAD capture, wake-word gating, spoken prompts and
mode transitions. Every decision about what to answer lives in
:class:`luna.service.LunaService`, shared with the web API.
"""

import random
from collections.abc import Callable

import numpy as np

from luna import config
from luna.domain.conversation import ConversationHistory
from luna.domain.interaction_mode import InteractionMode
from luna.domain.llm import LanguageModel
from luna.domain.phrases import PhraseSource
from luna.domain.router import Router
from luna.domain.stt import STT, Transcription
from luna.domain.tts import TTS
from luna.domain.vad import VAD
from luna.domain.wake_word import (
    VoiceInput,
    WakeWordEngine,
    WakeWordResult,
    WakeWordType,
    is_exit_command,
)
from luna.phrase_defaults import default_phrase_source
from luna.service import LunaService
from luna.tools.executor import Executor

VariantPicker = Callable[[tuple[str, ...]], str]

_default_phrase_source = default_phrase_source


class VoiceLoop:
    """End-to-end voice interaction state machine (BACKGROUND / FOREGROUND modes)."""

    def __init__(
        self,
        vad: VAD,
        stt: STT,
        tts: TTS,
        wake_word: WakeWordEngine,
        router: Router | None = None,
        executor: Executor | None = None,
        picker: VariantPicker = random.choice,
        model: LanguageModel | None = None,
        history: ConversationHistory | None = None,
        phrases: PhraseSource | None = None,
        service: LunaService | None = None,
    ) -> None:
        self._vad = vad
        self._stt = stt
        self._tts = tts
        self._wake_word = wake_word
        self._router = router or Router()
        self._picker = picker
        self._phrases = phrases or _default_phrase_source(self._router)
        self._service = service or LunaService(
            router=self._router,
            executor=executor,  # type: ignore[arg-type]
            model=model,
            history=history,
            phrases=self._phrases,
            stt=stt,
            tts=tts,
            picker=picker,
        )
        self._mode = InteractionMode.BACKGROUND

    # ─── Mode state lives in the service (one source of truth) ───

    @property
    def _conversational_mode(self) -> bool:
        return self._service.conversational_mode

    @_conversational_mode.setter
    def _conversational_mode(self, value: bool) -> None:
        self._service.set_conversational(value)

    @property
    def _voice_mode(self) -> bool:
        return self._service.voice_mode

    @_voice_mode.setter
    def _voice_mode(self, value: bool) -> None:
        self._service.set_voice_mode(value)

    def run(self) -> None:
        while True:
            if self._mode is InteractionMode.BACKGROUND:
                self._wait_cycle()
            else:
                self._foreground_cycle()

    def _wait_cycle(self) -> None:
        voice_input, result = self._capture()
        if result.type is WakeWordType.REMOVED:
            print("Nothing relevant heard; Luna keeps waiting.")
            return
        if result.type is WakeWordType.ACTIVATION_UNSURE:
            text = self._picker(self._phrases.unsure_variants())
            print(f'Speaking unclear-command prompt: "{text}"')
            self._tts.speak(text)
            self._recapture_cycle(enter_foreground=False)
            return
        if result.type is WakeWordType.ACTIVATION_ONLY:
            text = self._picker(self._phrases.prompt_variants())
            print(f'Speaking activation prompt: "{text}"')
            self._tts.speak(text)
            self._recapture_cycle(enter_foreground=True)
            return
        self._respond(voice_input.remaining_text)
        self._mode = InteractionMode.FOREGROUND

    def _recapture_cycle(self, enter_foreground: bool) -> None:
        voice_input, result = self._capture()
        if result.type is WakeWordType.ACTIVATION_ONLY:
            text = self._picker(self._phrases.prompt_variants())
            print("Wake word repeated while listening; prompting again.")
            self._tts.speak(text)
            self._recapture_cycle(enter_foreground=enter_foreground)
            return
        if result.type is WakeWordType.ACTIVATION_UNSURE:
            text = self._picker(self._phrases.unsure_variants())
            print("Command still unclear after the prompt; asking to repeat again.")
            self._tts.speak(text)
            self._recapture_cycle(enter_foreground=False)
            return
        text = result.remaining_text if result.wake_word_detected else voice_input.transcript
        self._respond(text)
        if enter_foreground:
            self._mode = InteractionMode.FOREGROUND

    def _foreground_cycle(self) -> None:
        voice_input, result = self._capture()
        if not voice_input.transcript.strip():
            print("Silence; Luna remains in foreground.")
            return
        text = result.remaining_text if result.wake_word_detected else voice_input.transcript
        if is_exit_command(text, config.FOREGROUND_EXIT_WORDS):
            farewell = self._picker(self._phrases.exit_phrases())
            print(f'Exiting foreground: "{farewell}"')
            self._tts.speak(farewell)
            self._mode = InteractionMode.BACKGROUND
            return
        if result.type is WakeWordType.ACTIVATION_ONLY:
            prompt = self._picker(self._phrases.prompt_variants())
            print("Bare wake word while foreground; prompting again.")
            self._tts.speak(prompt)
            return
        if result.type is WakeWordType.ACTIVATION_UNSURE:
            unclear = self._picker(self._phrases.unsure_variants())
            print("Command unclear while foreground; asking to repeat.")
            self._tts.speak(unclear)
            return
        self._respond(text)

    def _capture(self) -> tuple[VoiceInput, WakeWordResult]:
        print("Luna is listening...")
        audio = self._vad.listen()
        if audio.size == 0:
            removed = WakeWordResult(WakeWordType.REMOVED)
            return self._as_input(audio, Transcription("", 0.0), removed), removed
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
        result = self._service.handle_text(text, source="voice")
        if result.text:
            print(f"[{result.intent}] {result.text}")
            self._tts.speak(result.text)
