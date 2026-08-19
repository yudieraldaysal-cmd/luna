import unittest

import numpy as np

from luna.voice.energy_vad import EnergyVAD

BLOCK = 512
SR = 16000


def silence(blocks: int) -> list[np.ndarray]:
    return [np.zeros(BLOCK, dtype=np.float32) for _ in range(blocks)]


def speech(blocks: int, amplitude: float = 0.25) -> list[np.ndarray]:
    return [np.full(BLOCK, amplitude, dtype=np.float32) for _ in range(blocks)]


class EnergyVADTest(unittest.TestCase):

    def build(self) -> EnergyVAD:
        return EnergyVAD(
            threshold=0.035,
            sample_rate=SR,
            block_size=BLOCK,
            min_speech_ms=150,
            silence_duration_ms=1500,
            pre_buffer_ms=400,
        )

    def test_detects_voice_and_ends_on_silence(self) -> None:
        vad = self.build()
        for block in silence(20) + speech(30) + silence(100):
            done = vad.analyze_block(block)
            if done:
                break
        self.assertTrue(done)
        audio = vad.captured_audio()
        self.assertGreater(len(audio), 0)
        self.assertGreater(float(np.max(np.abs(audio))), 0.1)

    def test_pre_buffer_is_included(self) -> None:
        vad = self.build()
        expected_pre = 400 * SR // (1000 * BLOCK)
        blocks = silence(expected_pre + 10) + speech(30) + silence(100)
        done = None
        for block in blocks:
            done = vad.analyze_block(block)
            if done:
                break
        audio = vad.captured_audio()
        self.assertTrue(done)
        self.assertGreaterEqual(len(audio), (expected_pre + 30) * BLOCK)
        self.assertLess(float(np.max(np.abs(audio[:BLOCK]))), 0.035)

    def test_quiet_audio_never_triggers(self) -> None:
        vad = self.build()
        for _ in range(500):
            self.assertFalse(vad.analyze_block(silence(1)[0]))

    def test_short_burst_below_min_speech_ignored(self) -> None:
        vad = self.build()
        for block in silence(10) + speech(1) + silence(50):
            done = vad.analyze_block(block)
            if done:
                break
        audio = vad.captured_audio()
        self.assertEqual(audio.size, 0)


if __name__ == "__main__":
    unittest.main()