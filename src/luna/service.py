"""
LunaService — single decision core shared by the CLI voice loop and the web API.

It owns mode switches, the capability gate, deterministic routing and the
optional local language model. Adapters (voice loop, FastAPI routes) only
capture/play audio and render the text this service returns.
"""

import io
import random
import uuid
import wave
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from luna import config
from luna.domain.actions import ActionRequest, is_forbidden, parse_command
from luna.domain.capabilities.validation import validate
from luna.domain.control import ControlCommand, detect_control, is_control_phrase
from luna.domain.conversation import ConversationHistory
from luna.domain.interaction_mode import InteractionMode
from luna.domain.llm import LanguageModel
from luna.domain.permissions import Decision, PermissionGate
from luna.domain.phrases import PhraseSource
from luna.domain.prompt import PromptBuilder
from luna.domain.router import Intent, Router
from luna.tools.audit import AuditLog
from luna.tools.executor import Executor

VariantPicker = Callable[[tuple[str, ...]], str]


class LLMBackend(str, Enum):
    LOCAL = "local"
    REMOTE = "remote"
    RULES = "rules"  # fallback cuando no hay modelo


@dataclass
class LunaResponse:
    text: str
    intent: str
    backend: LLMBackend
    mode: InteractionMode
    conversational_mode: bool
    voice_mode: bool = False


@dataclass
class AudioTurnResult:
    transcript: str
    response_text: str
    intent: str
    backend: LLMBackend
    audio_wav: bytes
    voice_mode: bool = False


@dataclass
class LunaStatus:
    online: bool
    backend: LLMBackend
    mode: InteractionMode
    conversational_mode: bool
    version: str = "0.1.0"
    uptime_seconds: float = 0.0
    voice_mode: bool = False


_CONVERSATIONAL_INTENTS = frozenset({Intent.GREETING, Intent.FALLBACK})


class LunaService:
    """
    Core service that handles all Luna interactions.
    Can be used by VoiceLoop (CLI) or FastAPI (Web).
    """

    def __init__(
        self,
        router: Router,
        executor: Executor,
        model: Optional[LanguageModel] = None,
        history: Optional[ConversationHistory] = None,
        phrases: Optional[PhraseSource] = None,
        stt=None,
        tts=None,
        gate: Optional[PermissionGate] = None,
        audit: Optional[AuditLog] = None,
        picker: VariantPicker = random.choice,
    ) -> None:
        self._router = router
        self._executor = executor
        self._model = model
        self._history = history
        self._prompt_builder = PromptBuilder()
        self._phrases = phrases
        self._stt = stt
        self._tts = tts
        self._gate = gate or PermissionGate()
        self._audit = audit or AuditLog()
        self._picker = picker
        self._wake = None
        self._mode = InteractionMode.BACKGROUND
        self._conversational_mode = False
        self._voice_mode = False
        self._documents: dict[str, tuple[str, str]] = {}  # id -> (name, text)

    # ─── Public API ───

    def handle_text(self, text: str, context: str = "", source: str = "text") -> LunaResponse:
        """Process a text input and return the response."""
        command = detect_control(text)
        if command is not None:
            return self._apply_control(command)

        if context:
            text = f"{text}\n\n[Contexto de archivos adjuntos]\n{context}"

        if is_forbidden(text):
            return self._reply(
                "Eso no está permitido.",
                intent="forbidden",
                backend=LLMBackend.RULES,
            )

        request = parse_command(text)
        if request is not None and self._executor is not None:
            return self._run_action(request, source)

        response = self._router.respond(text)

        if (
            self._conversational_mode
            and self._model is not None
            and response.intent in _CONVERSATIONAL_INTENTS
        ):
            completion = self._complete(text)
            if completion is not None:
                return self._reply(
                    completion,
                    intent=f"llm:{response.intent.value}",
                    backend=self._detect_backend(),
                )

        return self._reply(
            response.text,
            intent=response.intent.value,
            backend=LLMBackend.RULES,
        )

    def handle_audio_wav(self, wav_bytes: bytes) -> AudioTurnResult:
        """Run a full voice turn: WAV bytes → STT → routing → TTS WAV bytes."""
        import numpy as np
        import soundfile as sf

        audio, sample_rate = sf.read(io.BytesIO(wav_bytes), dtype="float32", always_2d=False)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        if sample_rate != 16000:
            target_len = int(len(audio) * 16000 / sample_rate)
            audio = np.interp(
                np.linspace(0.0, 1.0, num=target_len),
                np.linspace(0.0, 1.0, num=len(audio)),
                audio,
            ).astype(np.float32)

        stt = self.ensure_stt()
        transcription = stt.transcribe(audio)
        result = self.handle_text(transcription.text, source="voice")
        reply_text = result.text or "Entendido."
        wav_out = self._synthesize_wav(reply_text)
        return AudioTurnResult(
            transcript=transcription.text,
            response_text=reply_text,
            intent=result.intent,
            backend=result.backend,
            audio_wav=wav_out,
            voice_mode=result.voice_mode,
        )

    def ensure_stt(self):
        if self._stt is None:
            from luna.voice.whisper_stt import WhisperSTT
            self._stt = WhisperSTT()
        return self._stt

    def ensure_tts(self):
        if self._tts is None:
            from luna.voice.kokoro_tts import KokoroTTS
            self._tts = KokoroTTS()
        return self._tts

    def synthesize_wav(self, text: str) -> bytes:
        """Synthesize speech for the given text and return WAV bytes."""
        return self._synthesize_wav(text)

    def _synthesize_wav(self, text: str) -> bytes:
        import numpy as np

        tts = self.ensure_tts()
        audio, sample_rate = tts.synthesize(text)
        pcm = np.clip(audio, -1.0, 1.0)
        pcm16 = (pcm * 32767).astype(np.int16)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(int(sample_rate))
            wav_file.writeframes(pcm16.tobytes())
        return buffer.getvalue()

    # ─── Wake word ───

    def _ensure_wake(self):
        if self._wake is None:
            from luna.voice.wake_whisper import WhisperWakeWord
            self._wake = WhisperWakeWord()
        return self._wake

    def check_wake(self, pcm_audio) -> tuple[bool, str]:
        """Transcribe buffered audio and tell whether the wake word opened it.

        Mode switches always pass the gate, so "modo voz total" / "desactivar
        modo voz total" work even when the utterance does not contain "Luna".
        """
        stt = self.ensure_stt()
        transcription = stt.transcribe(pcm_audio)
        if not transcription.text.strip():
            return False, ""
        if is_control_phrase(transcription.text):
            return True, transcription.text
        result = self._ensure_wake().analyze(
            transcription.text, confidence=transcription.confidence
        )
        from luna.domain.wake_word import WakeWordType

        if result.type is WakeWordType.REMOVED:
            return False, transcription.text
        return True, result.remaining_text.strip()

    # ─── Attached documents ───

    def add_document(self, name: str, text: str) -> str:
        document_id = uuid.uuid4().hex[:10]
        self._documents[document_id] = (name, text)
        return document_id

    def list_documents(self) -> list[dict]:
        return [
            {"id": doc_id, "name": name, "chars": len(text)}
            for doc_id, (name, text) in self._documents.items()
        ]

    def get_document(self, document_id: str) -> tuple[str, str] | None:
        return self._documents.get(document_id)

    def remove_document(self, document_id: str) -> bool:
        return self._documents.pop(document_id, None) is not None

    def build_context(self, document_ids: list[str] | None = None, limit: int = 12000) -> str:
        parts: list[str] = []
        used = 0
        for doc_id, (name, text) in self._documents.items():
            if document_ids is not None and doc_id not in document_ids:
                continue
            chunk = f"--- {name} ---\n{text}\n"
            if used + len(chunk) > limit:
                remaining = max(0, limit - used)
                parts.append(chunk[:remaining])
                break
            parts.append(chunk)
            used += len(chunk)
        return "\n".join(parts).strip()

    def get_status(self, uptime_seconds: float = 0.0) -> LunaStatus:
        """Return current system status."""
        return LunaStatus(
            online=self._check_online(),
            backend=self._detect_backend(),
            mode=self._mode,
            conversational_mode=self._conversational_mode,
            uptime_seconds=uptime_seconds,
            voice_mode=self._voice_mode,
        )

    # ─── Modes ───

    def toggle_conversational(self) -> bool:
        """Toggle conversational mode on/off."""
        self._conversational_mode = not self._conversational_mode
        return self._conversational_mode

    def set_conversational(self, enabled: bool) -> None:
        """Explicitly set conversational mode."""
        self._conversational_mode = enabled

    def toggle_voice_mode(self) -> bool:
        """Toggle hands-free (total voice) mode on/off."""
        self._voice_mode = not self._voice_mode
        return self._voice_mode

    def set_voice_mode(self, enabled: bool) -> None:
        """Explicitly set hands-free mode."""
        self._voice_mode = enabled

    @property
    def voice_mode(self) -> bool:
        return self._voice_mode

    @property
    def conversational_mode(self) -> bool:
        return self._conversational_mode

    # ─── Personality ───

    def get_personality_traits(self) -> dict:
        """Return current personality traits."""
        return self._prompt_builder.personality_traits

    def update_personality_traits(self, traits: dict) -> None:
        """Rebuild the prompt builder with the given traits."""
        self._prompt_builder = PromptBuilder(traits=traits)

    # ─── Internal methods ───

    def _reply(self, text: str, intent: str, backend: LLMBackend) -> LunaResponse:
        return LunaResponse(
            text=text,
            intent=intent,
            backend=backend,
            mode=self._mode,
            conversational_mode=self._conversational_mode,
            voice_mode=self._voice_mode,
        )

    def _apply_control(self, command: ControlCommand) -> LunaResponse:
        if command is ControlCommand.CONVERSATIONAL_ON:
            self._conversational_mode = True
            text = self._phrase(
                self._phrases.conversational_enable_variants()
                if self._phrases
                else config.CONVERSATIONAL_ENABLE_PROMPTS
            )
            return self._reply(text, intent="mode:conversational_on", backend=LLMBackend.RULES)
        if command is ControlCommand.CONVERSATIONAL_OFF:
            self._conversational_mode = False
            text = self._phrase(
                self._phrases.conversational_disable_variants()
                if self._phrases
                else config.CONVERSATIONAL_DISABLE_PROMPTS
            )
            return self._reply(text, intent="mode:conversational_off", backend=LLMBackend.RULES)
        if command is ControlCommand.VOICE_MODE_ON:
            self._voice_mode = True
            text = self._phrase(
                self._phrases.voice_mode_enable_variants()
                if self._phrases
                else config.VOICE_MODE_ENABLE_PROMPTS
            )
            return self._reply(text, intent="mode:voice_on", backend=LLMBackend.RULES)
        self._voice_mode = False
        text = self._phrase(
            self._phrases.voice_mode_disable_variants()
            if self._phrases
            else config.VOICE_MODE_DISABLE_PROMPTS
        )
        return self._reply(text, intent="mode:voice_off", backend=LLMBackend.RULES)

    def _phrase(self, variants: tuple[str, ...]) -> str:
        return self._picker(variants) if variants else ""

    def _run_action(self, request: ActionRequest, source: str) -> LunaResponse:
        tool_id = request.action_id.value
        _spec, error = validate(request)
        if error is not None:
            self._audit.record(tool_id, request.params, Decision.DENY.value, error, source)
            return self._reply(
                f"No puedo hacer eso: {error}.",
                intent=f"action_denied:{tool_id}",
                backend=LLMBackend.RULES,
            )

        permission = self._gate.check(request)
        if permission.decision is not Decision.ALLOW:
            self._audit.record(
                tool_id, request.params, permission.decision.value, permission.reason, source
            )
            return self._reply(
                "Eso no está permitido.",
                intent=f"action_denied:{tool_id}",
                backend=LLMBackend.RULES,
            )

        try:
            result = self._executor.perform(request)  # type: ignore[union-attr]
        except Exception as exc:  # noqa: BLE001 - a broken tool must not kill Luna
            self._audit.record(tool_id, request.params, Decision.ALLOW.value, f"error: {exc}", source)
            return self._reply(
                "No pude completar esa acción.",
                intent=f"action_error:{tool_id}",
                backend=LLMBackend.RULES,
            )

        self._audit.record(tool_id, request.params, Decision.ALLOW.value, result.feedback, source)
        return self._reply(
            result.feedback,
            intent=f"action:{tool_id}",
            backend=LLMBackend.RULES,
        )

    def _complete(self, text: str) -> str | None:
        """Generate a model reply; None when the backend failed."""
        if self._model is None:
            return None
        try:
            prompt = self._prompt_builder.build(text, self._history)
            completion = self._model.complete(prompt)
        except Exception as exc:
            print(f"[llm] generation failed: {exc}")
            return None
        reply = completion.text.strip()
        if not reply:
            return None
        if self._history is not None:
            self._history.add(text, reply)
        return reply

    def _detect_backend(self) -> LLMBackend:
        if self._model is None:
            return LLMBackend.RULES
        return LLMBackend.LOCAL

    def _check_online(self) -> bool:
        """Quick connectivity check."""
        try:
            import httpx
            resp = httpx.get(
                config.CONNECTIVITY_URL, timeout=config.CONNECTIVITY_TIMEOUT_SECONDS
            )
            return resp.status_code == 200
        except Exception:
            return False
