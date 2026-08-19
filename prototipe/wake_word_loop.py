from faster_whisper import WhisperModel

from energy_vad import EnergyVAD
from wake_word import WakeWordDetector


# =========================
# CONFIGURACIÓN
# =========================

SAMPLE_RATE = 16000

MODEL_PATH = "models/faster-whisper-base"

VAD_THRESHOLD = 0.035
SILENCE_DURATION_MS = 1500

WAKE_WORD = "luna"


# =========================
# CARGAR COMPONENTES
# =========================

print("=" * 50)
print("          LUNA — WAKE WORD")
print("=" * 50)

print("\nCargando Faster-Whisper...")

model = WhisperModel(
    MODEL_PATH,
    device="cpu",
    compute_type="int8",
)

print("✓ Whisper listo.")

vad = EnergyVAD(
    threshold=VAD_THRESHOLD,
    sample_rate=SAMPLE_RATE,
    silence_duration_ms=SILENCE_DURATION_MS,
)

wake_word = WakeWordDetector(WAKE_WORD)


# =========================
# LOOP
# =========================

print("\n" + "=" * 50)
print("Luna está esperando...")
print(f'Wake word: "{WAKE_WORD}"')
print("=" * 50)


while True:

    audio = vad.listen()

    if len(audio) == 0:
        continue

    print("\n🧠 Transcribiendo...")

    segments, info = model.transcribe(
        audio,
        beam_size=5,
    )

    text = "".join(
        segment.text
        for segment in segments
    ).strip()

    if not text:
        print("No se detectó texto.")
        continue

    print(f'📝 "{text}"')

    if wake_word.detect(text):

        print("\n" + "=" * 50)
        print("🌙 WAKE WORD DETECTADA")
        print("=" * 50)

        break

    print("Wake word no detectada.")
    print("Luna continúa esperando...\n")
