from faster_whisper import WhisperModel
from energy_vad import EnergyVAD

# ==================================================
# CONFIGURATION
# ==================================================


SAMPLE_RATE: int = 16000
VAD_THRESHOLD: float = 0.030
SILENCE_DURATION_MS = 1500

MODEL_PATH = "models/faster-whisper-base"


# =================================================
# LOAD WHISPER
# =================================================


print("=" * 50)
print("        LUNA v0.2 VOICE TEST")
print("=" * 50)

print("\nLoading Faster'Whisper")
model = WhisperModel(
    MODEL_PATH, device="cpu", compute_type="int8")

print("Whisper ready")


# =================================================
# CREATE VAD
# =================================================


vad = EnergyVAD(threshold=VAD_THRESHOLD,
                           sample_rate=SAMPLE_RATE,
                           silence_duration_ms=SILENCE_DURATION_MS)

# ================================================
# LISTEN
# ================================================


print("\nLuna is waiting....")
print("Speak when you want")

audio = vad.listen()

print(f"\nSpeach duration: {len(audio) / SAMPLE_RATE:.2f} seconds")

# ================================================
# WHISPER TIME
# ================================================


print("\nTranscribing....")

segments, info = model.transcribe(audio, beam_size=5,)

text = "".join(segment.text for segment in segments).strip()


# ================================================
# FINAL RESULT
# ================================================


print("\n" + "=" * 50)
print("TRANSCRIPTION:")

print(text)
print("=" * 50)

