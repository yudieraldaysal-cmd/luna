import numpy as np
import sounddevice as sd
from kokoro_onnx import Kokoro

from luna import config
from luna.domain.tts import TTS


def _resample(audio: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    samples_out = int(len(audio) * target_rate / source_rate)
    source = np.linspace(0.0, 1.0, num=len(audio))
    target = np.linspace(0.0, 1.0, num=samples_out)
    return np.interp(target, source, audio)


def _pad_tail(audio: np.ndarray, sample_rate: int, pad_ms: int = config.TTS_TAIL_PAD_MS) -> np.ndarray:
    pad_samples = int(sample_rate * pad_ms / 1000)
    if pad_samples <= 0:
        return audio
    return np.pad(audio, (0, pad_samples), mode="constant", constant_values=0)


class KokoroTTS(TTS):

    def __init__(
        self,
        model_path=config.KOKORO_MODEL_PATH,
        voices_path=config.KOKORO_VOICES_PATH,
        voice: str = config.KOKORO_VOICE,
        lang: str = config.KOKORO_LANG,
        device: int | None = config.DEVICE,
    ) -> None:
        self._kokoro = Kokoro(model_path=str(model_path), voices_path=str(voices_path))
        self._voice = voice
        self._lang = lang
        self._device = device

    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        audio, sample_rate = self._kokoro.create(
            text=text,
            voice=self._voice,
            speed=1.0,
            lang=self._lang,
        )
        return np.asarray(audio, dtype=np.float32), int(sample_rate)

    def speak(self, text: str) -> None:
        audio, sample_rate = self.synthesize(text)
        self._play(audio, sample_rate)

    def _play(self, audio: np.ndarray, sample_rate: int) -> None:
        try:
            sd.play(_pad_tail(audio, sample_rate), sample_rate, device=self._device)
            sd.wait()
        except sd.PortAudioError:
            device_rate = int(
                sd.query_devices(self._device if self._device is not None else sd.default.device[1])[
                    "default_samplerate"
                ]
            )
            resampled = _resample(audio, sample_rate, device_rate)
            sd.play(_pad_tail(resampled, device_rate), device_rate, device=self._device)
            sd.wait()