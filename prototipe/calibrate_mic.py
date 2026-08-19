import sounddevice as sd
import numpy as np
import time

SAMPLE_RATE = 16000
CHANNELS = 1
BLOCK_SIZE = 512
DURATION = 10


print("=" * 50)
print("       LUNA — CALIBRACIÓN DEL ENERGY VAD")
print("=" * 50)

print()
print("Durante los próximos 10 segundos:")
print()
print("  1. Mantente en silencio unos segundos.")
print("  2. Habla normalmente.")
print("  3. Habla un poco más lejos del micrófono.")
print("  4. Vuelve a guardar silencio.")
print()
print("Comenzando en 3...")
time.sleep(1)

print("2...")
time.sleep(1)

print("1...")
time.sleep(1)

print("🎙️ CALIBRANDO...\n")


rms_values = []


def callback(indata, frames, time_info, status):
    if status:
        print(status)

    audio = indata[:, 0]

    rms = np.sqrt(np.mean(audio ** 2))

    rms_values.append(rms)


with sd.InputStream(
    samplerate=SAMPLE_RATE,
    channels=CHANNELS,
    blocksize=BLOCK_SIZE,
    dtype="float32",
    callback=callback,
):
    time.sleep(DURATION)


rms_values = np.array(rms_values)

print("\n✓ Calibración terminada.\n")

print(f"RMS mínimo : {rms_values.min():.6f}")
print(f"RMS máximo : {rms_values.max():.6f}")
print(f"RMS medio  : {rms_values.mean():.6f}")

print("\nPercentiles:")

for percentile in [50, 75, 90, 95, 99]:
    value = np.percentile(rms_values, percentile)
    print(f"{percentile:>2}% → {value:.6f}")
