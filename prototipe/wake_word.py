import re


class WakeWordDetector:

    def __init__(self, wake_word: str = "luna"):
        self.wake_word = wake_word.lower().strip()

    def detect(self, text: str) -> bool:

        normalized_text = text.lower()

        # Eliminar puntuación
        normalized_text = re.sub(
            r"[^\w\s]",
            "",
            normalized_text,
            flags=re.UNICODE,
        )

        words = normalized_text.split()

        print(f"[WakeWord] Texto: {text!r}")
        print(f"[WakeWord] Normalizado: {normalized_text!r}")
        print(f"[WakeWord] Palabras: {words}")

        detected = self.wake_word in words

        print(f"[WakeWord] Detectada: {detected}")

        return detected


if __name__ == "__main__":

    detector = WakeWordDetector("luna")

    tests = [
        "Luna",
        "Hola Luna",
        "Hola Luna, ¿cómo estás hoy?",
        "LUNA.",
        "luna!",
        "Oye, Luna...",
        "Hola, luna ¿me escuchas?",
    ]

    for text in tests:

        print("\n--------------------")

        result = detector.detect(text)

        print(f"Resultado: {result}")
