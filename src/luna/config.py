from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

MODELS_DIR = BASE_DIR / "models"
ASSETS_DIR = BASE_DIR / "assets"

WHISPER_MODEL_PATH = MODELS_DIR / "faster-whisper-small"
LLM_MODEL_PATH = MODELS_DIR / "qwen3-1.7b-q4_k_m.gguf"
KOKORO_MODEL_PATH = ASSETS_DIR / "kokoro-v1.0.onnx"
KOKORO_VOICES_PATH = ASSETS_DIR / "voices-v1.0.bin"
LANG = "es"
STT_LANG = "es"
KOKORO_VOICE = "bf_isabella"
KOKORO_LANG = "es"

SAMPLE_RATE = 16000
BLOCK_SIZE = 512

VAD_THRESHOLD = 0.035
VAD_MIN_SPEECH_MS = 150
VAD_SILENCE_DURATION_MS = 1000
VAD_PRE_BUFFER_MS = 400

WAKE_WORD = "luna"
WAKE_CONFIDENCE_THRESHOLD = -0.7

TTS_TAIL_PAD_MS = 200

TERMINAL = "alacritty"
BROWSER_LAUNCH = ("omarchy", "launch", "browser")
WEBAPP_LAUNCH = ("omarchy", "launch", "webapp")
FILE_MANAGER_CMD = "xdg-open"
ALLOWED_FOLDER_ROOTS = (Path.home(),)
FOLDER_SKIP_HIDDEN = True
FOLDER_INDEX_TTL_SECONDS = 60
# `mode` decides how a known web destination is opened:
#   "browser" -> a normal tab in the user's browser
#   "webapp"  -> an Omarchy web-app window (PWA)
WEB_APPS = {
    "youtube": {"url": "https://youtube.com/", "mode": "browser"},
    "whatsapp": {"url": "https://web.whatsapp.com/", "mode": "webapp"},
}
# Only these schemes may be launched as a generic URL.
ALLOWED_URL_SCHEMES = frozenset({"http", "https"})

PLAYERCTL_CMD = ("playerctl",)
MUSIC_ROOT = Path.home() / "Music"
MUSIC_LAUNCH = ("mpv", "--shuffle", "--no-video")
VIDEO_LAUNCH = ("mpv",)
ALLOWED_MEDIA_ROOTS = (Path.home() / "Videos", Path.home() / "Music")
MEDIA_SKIP_HIDDEN = True
MEDIA_INDEX_TTL_SECONDS = 60
MEDIA_EXTENSIONS = frozenset(
    {
        ".mp3",
        ".flac",
        ".ogg",
        ".opus",
        ".wav",
        ".m4a",
        ".mp4",
        ".mkv",
        ".webm",
        ".avi",
        ".mov",
    }
)
MONITOR_LAUNCH = (TERMINAL, "-e", "btop")

PROMPT_TEXT = "¿Dime?"

FOREGROUND_EXIT_WORDS = ("descansa",)
FOREGROUND_EXIT_PHRASES = ("Claro, te espero.", "De acuerdo, hasta luego.")

CONVERSATIONAL_ENABLE_PROMPTS = (
    "Modo charla activado. Ahora puedo conversar contigo.",
    "Entendido, entramos en modo charla.",
    "Activado. ¿De qué quieres hablar?",
)
CONVERSATIONAL_DISABLE_PROMPTS = (
    "Modo charla desactivado. Vuelvo al modo normal.",
    "Entendido, modo normal restaurado.",
    "Desactivado. Aquí estoy para lo que necesites.",
)

VOICE_MODE_ENABLE_PROMPTS = (
    "Modo voz total activado. Puedes hablarme sin pulsar nada.",
    "Voz total activada. Te escucho de forma continua.",
    "Listo, modo voz total. Sigue hablando cuando quieras.",
)
VOICE_MODE_DISABLE_PROMPTS = (
    "Modo voz total desactivado. Vuelvo al pulsador.",
    "Voz total desactivada. Te escucho solo mientras mantengas espacio.",
    "De acuerdo, desactivo la escucha continua.",
)

LLM_MAX_TOKENS = 120
LLM_TEMPERATURE = 0.8
LLM_HISTORY_TURNS = 6
LLM_CONTEXT_TOKENS = 4096

PHRASE_MORNING_HOURS = (6, 13)
PHRASE_AFTERNOON_HOURS = (13, 20)
PHRASE_EVENING_HOURS = (20, 24)
PHRASE_NIGHT_HOURS = (0, 6)
PHRASE_MORNING_PROMPTS = (
    "¡Buenos días! ¿Dime?",
    "Buenos días, te escucho.",
    "Buenos días, ¿qué necesitas?",
)
PHRASE_AFTERNOON_PROMPTS = (
    "¿Dime?",
    "Buenas tardes, dime.",
    "Te escucho.",
)
PHRASE_EVENING_PROMPTS = (
    "Buenas noches, ¿dime?",
    "¿Sí? Te escucho.",
)
PHRASE_NIGHT_PROMPTS = (
    "¿Sí?",
    "Te escucho.",
    "Dime.",
)

DEVICE = None

# Web server config
WEB_HOST = "0.0.0.0"
WEB_PORT = 8080

# Local state (audit trail, future memory)
STATE_DIR = Path.home() / ".local" / "state" / "luna"
AUDIT_LOG_PATH = STATE_DIR / "audit.jsonl"

# Connectivity probe used by the status endpoint
CONNECTIVITY_URL = "https://cloudflare.com/cdn-cgi/trace"
CONNECTIVITY_TIMEOUT_SECONDS = 2.0
