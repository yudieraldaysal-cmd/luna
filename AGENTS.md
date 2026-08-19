# Luna — Agent Instructions

Before modifying the project:

1. Read LUNA_manifest.md.
2. Read LUNA_design_constitution.md.
3. Read LUNA_project_context.md.
4. Read LUNA_architecture.md.
5. Read the relevant architecture documentation.
6. Inspect existing code before proposing changes.

Never:
- Replace architecture merely for convenience.
- Introduce a dependency without justification.
- Couple Luna to a specific AI provider unnecessarily.
- Allow an LLM to execute system actions directly.
- Remove safety/permission boundaries.
- Create duplicate functionality without checking existing modules.
- Modify core principles to accommodate an implementation.

Prefer:
- Small modules.
- Explicit interfaces.
- Strong typing.
- Testable components.
- Replaceable implementations.
- Local/offline-capable solutions.
- Clear separation between reasoning and execution.

When uncertain about a design decision:
- Do not silently choose the option with the largest architectural impact.
- Document the uncertainty.
- Ask for clarification when the decision affects Luna's identity or core architecture.
