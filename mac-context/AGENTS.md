# Continuity protocol

This machine has a shared memory store at `~/agent-memory/`.

If you are an AI agent working here:

1. **Start** — call `memory.brief` (MCP) or read `~/agent-memory/MEMORY.md`,
   `facts.jsonl` and the tail of `sessions.jsonl`.
2. **During** — store durable decisions, gotchas and preferences with
   `memory.remember`. Do not store secrets.
3. **End** — call `memory.log_session` with a summary, next steps and the files
   you touched.

Storage:

- `MEMORY.md` — curated, stable context (human-editable).
- `facts.jsonl` — atomic facts, append-only with tombstones.
- `sessions.jsonl` — session summaries.
- `projects/*.md` — per-project state.

The same store is used by local agents and by browser AIs connected through the
MCP proxy on `localhost:3006`, so context carries across all of them.
