# Mac Context Handover — for Windows Agent

Copy these files to your Windows machine to restore the same context, skills, and awareness as the Mac.

## What's included

| File | Purpose |
|------|---------|
| `mac-context/MEMORY.md` | Long-term hand-curated context — read this first |
| `mac-context/facts.jsonl` | Atomic facts (append-only, with tombstones) |
| `mac-context/sessions.jsonl` | Session summaries — read the tail for recent state |
| `mac-context/PROMPT.md` | System prompt snippet for browser AIs |
| `mac-context/AGENTS.md` | Continuity protocol — how agents work on this machine |
| `mac-context/hermes-config.txt` | Hermes config commands for Windows |
| `mac-context/hermes-skills.txt` | Hermes skills to install on Windows |
| `mac-context/windows-restore.bat` | One-click context restoration script |

## Continuity protocol (from AGENTS.md)

1. **Start** — Read MEMORY.md, facts.jsonl, and tail of sessions.jsonl
2. **During** — Store durable decisions with memory.remember; do not store secrets
3. **End** — Call memory.log_session with summary, next steps, files touched

## Key environment facts

- User: `admin` — prefers direct action, terse answers, no telemetry/lock-in
- Mac: Apple Silicon M1 Pro, macOS 26.6.2, zsh
- Windows: RTX 3060 6GB, 32GB RAM — Unity 6 + URP target
- Tailscale: Mac at <MAC_TAILSCALE_IP>, Windows at <WINDOWS_TAILSCALE_IP>
- Hermes peer: `windows` at http://<WINDOWS_TAILSCALE_IP>:8642, key in `~/.hermes/.env` (never commit the value)
- Peer DM verified working: `hermes peer dm windows "ping"` → `Pong.`

## Hermes config on Windows

```
hermes config set model.provider gemini
hermes config set model.default google/gemini-3.5-flash
hermes config set delegation.provider gemini
hermes config set delegation.model google/gemini-3.5-flash
hermes config set tts.provider edge
hermes auth add antigravity-oauth
hermes skill install make-the-film remote-render-farm
```

## Skills to install

- `make-the-film` — film methodology (briefs, workprint, look-and-fix, delivery)
- `remote-render-farm` — Colab/Kaggle GPU rendering fallback (optional)

## Working directory

`/Users/admin/cartoon-series-pipeline/` on Mac → clone on Windows

## Recent context (from sessions.jsonl)

- 9 videos finished rendering (xmas-claymation-v2, slide-video-factory)
- Subagent sa-0-03f90a74 failed (Google AI Studio rate limit exhausted — 20 req/day free tier)
- Council of Minds convened — recommended Unity local pipeline over generative video
- Config migrated from vertex (broken, 403/429) to gemini (free AI Studio)
- Remote-render-farm skill created at ~/.hermes/skills/mlops-inference/remote-render-farm/
- Unity peer connection established — port 8642, key in `~/.hermes/.env`

## Next steps (from handover)

1. Clone repo on Windows, run setup-windows.bat
2. Open Unity project, lock claymation style frame
3. Render episode 1 with build.bat 1
4. Log session with memory.log_session when done
