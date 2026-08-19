Luna Voice Prototype — Phase 0

STATUS: COMPLETE

Input:
Microphone
    ↓
Energy VAD
    ↓
Faster-Whisper
    ↓
Text Normalizer
    ↓
Wake Word Detector

Output:
Detected wake word

Current components:

VAD:
Energy-based custom implementation.
Temporary implementation intended to be replaceable by Silero VAD.

STT:
Faster-Whisper.

TTS:
Kokoro ONNX.

Wake Word:
Temporary Whisper-based detector.

Known limitations:
- Whisper may misinterpret "Luna" phonetically.
- Whisper may detect "Luna" in another language/script.
- Dedicated acoustic wake-word detection is planned.

Validated:
- Microphone capture
- Voice segmentation
- Silence detection
- Pre-buffer
- In-memory audio processing
- Speech transcription
- Wake-word detection
- Text normalization
