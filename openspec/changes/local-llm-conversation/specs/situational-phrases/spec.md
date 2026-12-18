## Purpose

Makes Luna's activation, unsure and exit phrases come from replaceable pools with time-of-day awareness, enriching the wake-word interaction without adding any inference latency.

## ADDED Requirements

### Requirement: Replaceable phrase pools
The interaction loop SHALL obtain activation prompts, unsure prompts and exit phrases from a single phrase-source abstraction, so the pool origin can change without altering loop behavior.

#### Scenario: Pool source swap is transparent
- **WHEN** a different phrase-source implementation provides the pools
- **THEN** the interaction flow for activation, unsure and exit cases remains unchanged

### Requirement: Time-of-day buckets
Activation prompts SHALL be selected from the bucket matching the current hour of day (morning, afternoon, evening, night), determined by an injectable clock.

#### Scenario: Morning activation sounds morning-aware
- **WHEN** the user activates Luna during the configured morning hours
- **THEN** the spoken activation prompt belongs to the morning bucket

#### Scenario: Night activation stays subdued
- **WHEN** the user activates Luna late at night
- **THEN** the spoken activation prompt belongs to the night bucket

### Requirement: Bucket fallback coverage
Every hour of the day MUST resolve to a non-empty activation pool; a missing or empty bucket SHALL fall back to the default pool.

#### Scenario: Missing bucket degrades to default
- **WHEN** the current bucket has no phrases configured
- **THEN** an activation prompt is still selected from the default pool

### Requirement: Deterministic selection latency
Phrase selection SHALL complete through pure deterministic logic without model inference.

#### Scenario: No inference on activation prompt
- **WHEN** the wake word is detected and a confirmation phrase is needed
- **THEN** the phrase is chosen without invoking any language model
