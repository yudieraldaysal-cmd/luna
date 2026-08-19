import queue

import numpy as np
import sounddevice as sd

from luna import config


def _rms(audio: np.ndarray) -> float:
    return float(np.sqrt(np.mean(audio**2)))


class EnergyVAD:
    """Segments speech from a microphone stream using a block-energy threshold."""

    def __init__(
        self,
        threshold: float = config.VAD_THRESHOLD,
        sample_rate: int = config.SAMPLE_RATE,
        block_size: int = config.BLOCK_SIZE,
        min_speech_ms: int = config.VAD_MIN_SPEECH_MS,
        silence_duration_ms: int = config.VAD_SILENCE_DURATION_MS,
        pre_buffer_ms: int = config.VAD_PRE_BUFFER_MS,
    ) -> None:
        self.threshold = threshold
        self.sample_rate = sample_rate
        self.block_size = block_size
        self._min_speech_blocks = max(1, min_speech_ms * sample_rate // (1000 * block_size))
        self._silence_blocks = max(1, silence_duration_ms * sample_rate // (1000 * block_size))
        self._pre_buffer_blocks = max(1, pre_buffer_ms * sample_rate // (1000 * block_size))
        self._pre_buffer: list[np.ndarray] = []
        self._recording: list[np.ndarray] = []
        self._speech_detected = False
        self._speech_blocks = 0
        self._silent_blocks = 0

    def _reset(self) -> None:
        self._pre_buffer.clear()
        self._recording.clear()
        self._speech_detected = False
        self._speech_blocks = 0
        self._silent_blocks = 0

    def analyze_block(self, block: np.ndarray) -> bool:
        """Feed one audio block into the state machine; True when the utterance ends."""
        rms_value = _rms(block)

        if not self._speech_detected:
            self._pre_buffer.append(block)
            if len(self._pre_buffer) > self._pre_buffer_blocks:
                self._pre_buffer.pop(0)
            if rms_value >= self.threshold:
                self._speech_blocks += 1
            else:
                self._speech_blocks = 0
            if self._speech_blocks >= self._min_speech_blocks:
                self._speech_detected = True
                self._recording.extend(self._pre_buffer)
                self._pre_buffer.clear()
                self._recording.append(block)
            return False

        self._recording.append(block)
        if rms_value < self.threshold:
            self._silent_blocks += 1
        else:
            self._silent_blocks = 0
        if self._silent_blocks >= self._silence_blocks:
            return True
        return False

    def captured_audio(self) -> np.ndarray:
        if not self._recording:
            return np.array([], dtype=np.float32)
        return np.concatenate(self._recording)

    def listen(self) -> np.ndarray:
        """Block until an utterance is captured and return it as mono float32."""
        self._reset()
        audio_queue: queue.Queue[np.ndarray] = queue.Queue()

        def callback(indata, frames, time_info, status) -> None:
            if status:
                print(status)
            audio_queue.put(indata[:, 0].copy())

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            blocksize=self.block_size,
            dtype="float32",
            callback=callback,
        ):
            while True:
                if self.analyze_block(audio_queue.get()):
                    break

        return self.captured_audio()