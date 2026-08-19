from kokoro_onnx import Kokoro
import soundfile as sf

from pathlib import Path



#RUTAS
BASE_DIR = Path(__file__).resolve().parent

ASSETS_DIR = BASE_DIR / "assets"
MODEL_PATH = ASSETS_DIR / "kokoro-v1.0.onnx"
VOICES_PATH = ASSETS_DIR / "voices-v1.0.bin"

""" iniciar kokoro """

kokoro = Kokoro(model_path = str(MODEL_PATH), voices_path = str(VOICES_PATH))

""" texto inicial """

text = ("Hello everyone. My name is Luna. "
        "This is the first time I ever have spoken. "
        "Today is the beginning of a very long jurney. ")



# GENERAR AUDIO
#

audio, sample_rate = kokoro.create(text=text, voice="af_heart", speed=1.0, lang='en-us')


#GUARDAR

sf.write("first_words.wav", audio, sample_rate)

print("audio generado correctamente")
