

## Context

`VoiceLoop` already processes every utterance through the pipeline: wake word -> STT -> Router -> actions -> TTS. The LLM (if active) receives a system prompt built by `PromptBuilder`. No changes to the orchestration flow are needed; the personality script simply modifies the system prompt that is already being constructed.

## Goals / Non-Goals

**Goals**
- Personality defined in a single TOML file that is easy to read and modify.
- Traits injected into the system prompt for all LLM calls.
- Default traits that make Luna sound natural, friendly, and coherent.
- No changes to the reasoning pipeline, model selection, or wake word logic.

**Non-Goals**
- No personality learning or adaptation across sessions.
- No per-user profiling.
- No integration with the offline/remote LLM selection (this change is backend-agnostic).

## Decisions

### D1: TOML file location
`assets/personality/luna_base.toml` — kept alongside other assets, version-controlled, simple format.

### D2: PromptBuilder personality injection
`PromptBuilder.build()` now accepts an optional `personality_data` dict (loaded from the TOML). If present, it appends a block like:

```
# Personality
# - humor: moderate
# - sarcasm: low (only in non-serious contexts)
# - curiosity: moderate
# - amability: high
# - seriousness: moderate
# Directive: be friendly and natural. Use moderate humor. Do not be sarcastic when the user seems upset. Show curiosity about the user's needs. Be amable and supportive. Maintain a moderate level of seriousness.
```

If no personality TOML is found, the directive block is omitted and the LLM uses its default behavior.

### D3: Trait defaults and restrictions
- `sarcasm: low` means the LLM should avoid sarcastic remarks, especially when the user's tone appears serious or the context appears sensitive.
- `sarcasm: moderate` allows sarcasm only when the user's intent appears playful.
- `humor: moderate` allows light-hearted comments but not goofy or absurd humor.
- `seriousness: moderate` ensures Luna remains grounded and does not become overly playful in sensitive contexts.

### D4: No backend changes
The personality script operates at the system-prompt level, completely detached from whether the LLM is local (Qwen3-1.7B) or remote (OpenRouter). The same TOML and prompt block are used for both.

## Risks / Trade-offs

- If the TOML file is misconfigured (e.g., syntax error), VoiceLoop should gracefully fall back to defaults rather than crashing.
- Overly restrictive sarcasm/humor rules may make Luna sound stiff; the defaults are calibrated to be natural but safe.
- The personality is static; if the user wants Luna to evolve, that belongs in a future change (memory + learned preferences).
