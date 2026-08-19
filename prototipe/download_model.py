from huggingface_hub import snapshot_download

MODEL_ID = "Systran/faster-whisper-base"
MODEL_DIR = "models/faster-whisper-base"

print("=" * 50)
print("       LUNA — DESCARGA DEL MODELO STT")
print("=" * 50)
print()
print(f"Modelo: {MODEL_ID}")
print(f"Destino: {MODEL_DIR}")
print()

print("Iniciando descarga...\n")

path = snapshot_download(
    repo_id=MODEL_ID,
    local_dir=MODEL_DIR,
)

print("\n✓ Descarga completada.")
print(f"✓ Modelo disponible en: {path}")
