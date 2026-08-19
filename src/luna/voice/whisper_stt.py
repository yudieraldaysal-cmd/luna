import numpy as np
from faster_whisper import WhisperModel

from luna import config
from luna.domain.stt import STT, Transcription


class WhisperSTT(STT):

    def __init__(
        self,
        model_path=config.WHISPER_MODEL_PATH,
        device: str = "cpu",
        compute_type: str = "int8",
    ) -> None:
        self._model = WhisperModel(str(model_path), device=device, compute_type=compute_type)

    def transcribe(self, audio: np.ndarray) -> Transcription:
        segments, info = self._model.transcribe(audio, beam_size=5)
        text = "".join(segment.text for segment in segments).strip()
        return Transcription(text=text, confidence=float(info.avg_logprob))