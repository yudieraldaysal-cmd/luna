#!/usr/bin/env python3
"""Compare local TTS voices on the same Spanish phrases.

This is an experiment, not part of the runtime: it writes WAV files so a human
can choose with their ears before any adapter is replaced. It never plays audio.

Usage:
    PYTHONPATH=src .venv/bin/python scripts/tts_bench.py
    PYTHONPATH=src .venv/bin/python scripts/tts_bench.py --out /tmp/luna_voices
    .venv/bin/python scripts/tts_bench.py --piper /path/to/es_ES-voice.onnx --out /tmp/luna_voices

Kokoro voices included in assets/voices-v1.0.bin that speak Spanish:
    ef_dora (female), em_alex (male), em_santa (male)
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

PHRASES = (
    "Hola, soy Luna. Estoy aquí para acompañarte.",
    "He abierto el navegador y tu música está sonando.",
)

# (voice, speed) pairs worth hearing first. bf_isabella is the current default.
KOKORO_CANDIDATES = (
    ("bf_isabella", 1.0),  # current
    ("bf_isabella", 0.95),
    ("ef_dora", 1.0),
    ("ef_dora", 0.92),
    ("em_alex", 1.0),
    ("em_santa", 1.0),
)


def slug(text: str) -> str:
    keep = [c if c.isalnum() else "_" for c in text.lower()]
    return "".join(keep)[:30].strip("_")


def run_kokoro(out_dir: Path) -> list[Path]:
    from kokoro_onnx import Kokoro

    root = Path(__file__).resolve().parents[1]
    kokoro = Kokoro(
        model_path=str(root / "assets" / "kokoro-v1.0.onnx"),
        voices_path=str(root / "assets" / "voices-v1.0.bin"),
    )
    written: list[Path] = []
    for voice, speed in KOKORO_CANDIDATES:
        for index, phrase in enumerate(PHRASES, start=1):
            audio, rate = kokoro.create(text=phrase, voice=voice, speed=speed, lang="es")
            audio = np.asarray(audio, dtype=np.float32)
            target = out_dir / f"kokoro_{voice}_s{speed}_{index}.wav"
            sf.write(target, audio, int(rate))
            written.append(target)
            print(f"kokoro {voice} speed={speed} frase {index}: {target}")
    return written


def run_piper(out_dir: Path, model: Path) -> list[Path]:
    piper = shutil.which("piper")
    if piper is None:
        print("piper no está en el PATH; se omite la comparación con Piper.")
        return []
    if not model.exists():
        print(f"modelo Piper no encontrado: {model}")
        return []
    written: list[Path] = []
    for index, phrase in enumerate(PHRASES, start=1):
        target = out_dir / f"piper_{model.stem}_{index}.wav"
        try:
            subprocess.run(
                [piper, "--model", str(model), "--output_file", str(target)],
                input=phrase.encode("utf-8"),
                check=True,
                capture_output=True,
            )
        except subprocess.CalledProcessError as exc:
            print(f"piper falló en la frase {index}: {exc.stderr.decode('utf-8', 'ignore')}")
            continue
        written.append(target)
        print(f"piper {model.stem} frase {index}: {target}")
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Banco de pruebas de voces TTS locales")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("/tmp/luna_tts_bench"),
        help="carpeta de salida para los WAV (por defecto /tmp/luna_tts_bench)",
    )
    parser.add_argument(
        "--piper",
        type=Path,
        default=None,
        help="ruta opcional a un modelo .onnx de Piper (p. ej. es_ES-davefx-medium.onnx)",
    )
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    written = run_kokoro(args.out)
    if args.piper is not None:
        written.extend(run_piper(args.out, args.piper))

    print(f"\n{len(written)} muestras escritas en {args.out}")
    print("Escúchalas y elige voz/velocidad antes de tocar el adaptador de TTS.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
