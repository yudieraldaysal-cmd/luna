import numpy as np
from faster_whisper import WhisperModel

from luna import config
from luna.domain.stt import STT, Transcription


class WhisperSTT(STT):

    def __init__(
        self,
        model_path=config.WHISPER_MODEL_PATH,
        language: str | None = config.STT_LANG,
        device: str = "cpu",
        compute_type: str = "int8",
    ) -> None:
        self._model = WhisperModel(str(model_path), device=device, compute_type=compute_type)
        self._language = language

    def transcribe(self, audio: np.ndarray) -> Transcription:
        segments, info = self._model.transcribe(audio, beam_size=5, language=self._language)
        text_parts: list[str] = []
        log_probs: list[float] = []
        for segment in segments:
            text_parts.append(segment.text)
            log_probs.append(float(segment.avg_logprob))
        text = "".join(text_parts).strip()
        confidence = float(np.mean(log_probs)) if log_probs else float(info.language_probability)
        return Transcription(text=text, confidence=confidence)