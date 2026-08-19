import queue

import numpy as np
import sounddevice as sd


class EnergyVAD:

    def __init__(
        self,
        threshold: float = 0.035,
        sample_rate: int = 16000,
        block_size: int = 512,
        min_speech_ms: int = 150,
        silence_duration_ms: int = 1500,
        pre_buffer_ms: int = 400,
    ):
        self.threshold = threshold
        self.sample_rate = sample_rate
        self.block_size = block_size

        self.min_speech_blocks = max(
            1,
            int(
                (min_speech_ms / 1000)
                * sample_rate
                / block_size
            ),
        )

        self.silence_blocks = max(
            1,
            int(
                (silence_duration_ms / 1000)
                * sample_rate
                / block_size
            ),
        )

        self.pre_buffer_blocks = max(
            1,
            int(
                (pre_buffer_ms / 1000)
                * sample_rate
                / block_size
            ),
        )

    @staticmethod
    def _calculate_rms(audio: np.ndarray) -> float:
        return float(np.sqrt(np.mean(audio ** 2)))

    def listen(self) -> np.ndarray:

        audio_queue: queue.Queue[np.ndarray] = queue.Queue()

        def callback(indata, frames, time_info, status):

            if status:
                print(status)

            audio_queue.put(indata[:, 0].copy())

        pre_buffer: list[np.ndarray] = []
        recording: list[np.ndarray] = []

        speech_detected = False
        speech_blocks = 0
        silent_blocks = 0

        print("Luna está escuchando...")

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            blocksize=self.block_size,
            dtype="float32",
            callback=callback,
        ):

            while True:

                audio = audio_queue.get()

                rms = self._calculate_rms(audio)

                # -------------------------
                # ESPERANDO VOZ
                # -------------------------

                if not speech_detected:

                    pre_buffer.append(audio)

                    if len(pre_buffer) > self.pre_buffer_blocks:
                        pre_buffer.pop(0)

                    if rms >= self.threshold:

                        speech_blocks += 1

                    else:

                        speech_blocks = 0

                    if speech_blocks >= self.min_speech_blocks:

                        speech_detected = True

                        recording.extend(pre_buffer)

                        pre_buffer.clear()

                        recording.append(audio)

                        print("🎙️ Voz detectada...")

                    continue

                # -------------------------
                # GRABANDO
                # -------------------------

                recording.append(audio)

                if rms < self.threshold:

                    silent_blocks += 1

                else:

                    silent_blocks = 0

                # -------------------------
                # FIN DE HABLA
                # -------------------------

                if silent_blocks >= self.silence_blocks:

                    print("🔇 Fin de habla detectado.")

                    break

        if not recording:

            return np.array([], dtype=np.float32)

        return np.concatenate(recording)
