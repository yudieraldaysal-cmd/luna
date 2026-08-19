from faster_whisper import WhisperModel


print("Cargando Whisper...")
model = WhisperModel(
    "models/faster-whisper-base",
    device="cpu",
    compute_type="int8",
)

print("Whisper cargado.")


audio_path = "vad_test.wav"

segments, info = model.transcribe(
    audio_path,
    beam_size=5,
)

print(f"Idioma detectado: {info.language}")
print(f"Probabilidad: {info.language_probability:.2f}")

print("\nTranscripción:")

for segment in segments:
    print(segment.text)
