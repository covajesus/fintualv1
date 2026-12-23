# LLM Conversations

The challenge asks to share any LLM conversations used to build the solution. All sessions below
were held with the Cursor coding agent, listed in chronological order:

| # | Conversation | Date (UTC-3) | Purpose |
|---|---|---|---|
| 1 | [01 — Initial Challenge & Full-Stack Specification](01-initial-challenge-and-spec.md) | 2026-12-21 23:44 | Initial breakdown of the Fintual challenge and first full-stack specification draft. |
| 2 | [02 — Python Architecture Specification](02-python-architecture-spec.md) | 2026-12-21 23:57 | Refining the Python-focused hexagonal architecture and domain model specification. |
| 3 | [03 — Prompt Engineering & Financial Edge Cases](03-prompt-engineering-and-edge-cases.md) | 2026-12-22 00:01 | Refining the final specification and clarifying negative prices, zero prices, whole vs. fractional shares, and initial state. |
| 4 | [04 — Implementation & Verification Session](04-implementation-and-verification.md) | 2026-12-22 00:10 | Final specification and full build session (pure domain, FastAPI, MySQL 8, Vue 3, unit/property/integration/E2E tests, CI, and documentation). |

## Notes on formatting

- Exported from Cursor's local agent transcripts with [`scripts/export_llm_conversations.py`](../../scripts/export_llm_conversations.py).
- Internal IDE tags, background shell notifications, and local machine paths were stripped; consecutive assistant progress updates were merged into single turns.
- Light copy-editing (spelling and punctuation) was applied to short user prompts for readability without changing their meaning or decisions.
