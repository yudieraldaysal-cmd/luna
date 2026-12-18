import re
from pathlib import Path

from luna.config import LLM_CONTEXT_TOKENS, LLM_MAX_TOKENS, LLM_TEMPERATURE
from luna.domain.llm import Completion, Message

_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)
_THINK_OPEN = "<think>"
_NO_THINK = "\n/no_think"


def _with_soft_switch(messages: tuple[Message, ...]) -> list[dict]:
    payload = []
    for m in messages:
        content = m.content
        if m.role == "system":
            content = f"{content}{_NO_THINK}"
        payload.append({"role": m.role, "content": content})
    return payload


def strip_reasoning(text: str) -> str:
    cleaned = _THINK_BLOCK.sub("", text)
    opened = cleaned.find(_THINK_OPEN)
    if opened != -1:
        cleaned = cleaned[:opened]
    return cleaned.strip()


class LlamaCppModel:
    """Runs a local GGUF model on CPU through llama-cpp-python."""

    def __init__(
        self,
        llm: object,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
    ) -> None:
        self._llm = llm
        self._max_tokens = max_tokens
        self._temperature = temperature

    @classmethod
    def load(
        cls,
        model_path: Path,
        n_ctx: int = LLM_CONTEXT_TOKENS,
        verbose: bool = False,
    ) -> "LlamaCppModel | None":
        try:
            from llama_cpp import Llama

            llm = Llama(
                model_path=str(model_path),
                n_ctx=n_ctx,
                n_gpu_layers=0,
                jinja=True,
                verbose=verbose,
            )
        except Exception as exc:
            print(f"[llm] load failed: {exc}")
            return None
        return cls(llm)

    def complete(self, messages: tuple[Message, ...]) -> Completion:
        kwargs: dict = {
            "messages": _with_soft_switch(messages),
            "max_tokens": self._max_tokens,
            "temperature": self._temperature,
        }
        try:
            result = self._llm.create_chat_completion(  # type: ignore[attr-defined]
                chat_template_kwargs={"enable_thinking": False},
                **kwargs,
            )
        except TypeError:
            result = self._llm.create_chat_completion(**kwargs)  # type: ignore[attr-defined]
        choice = (result.get("choices") or [{}])[0]
        raw_text = choice.get("message", {}).get("content", "") or ""
        text = strip_reasoning(raw_text)
        if not text:
            raise RuntimeError("model returned an empty reply")
        return Completion(text=text, finish_reason=choice.get("finish_reason", "stop"))
