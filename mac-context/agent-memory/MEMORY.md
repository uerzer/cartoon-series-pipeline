# Agent memory

Long-term, hand-curated context. Read this before starting work.
For incremental facts use the `memory` MCP server (`remember`), not this file.
This file is for the things that should always be true.

## Who

- User: `admin`, MacBook Pro (Apple silicon, Darwin arm64, macOS 26.6.2), zsh.
- Prefers direct action over explanation; dislikes third-party telemetry and lock-in.
- Wants browser AIs (AI Studio, ChatGPT, Claude web) to have the same machine
  access as local agents.

## How the machine is wired

- Local agents (OpenCode, Claude Code, Cursor, Codex, Hermes) run on the machine
  and have direct filesystem access.
- Browser AIs reach it through the patched MCP SuperAssistant extension, which is
  pinned to `http://localhost:3007/mcp`.
- `~/.mcp-sanitizer.js` forwards 3007 -> 3006 and strips `outputSchema` from tool
  lists (the extension's AJV fails under MV3 CSP otherwise). Never declare
  `outputSchema` in a tool or the extension shows "0 of 0 tools".
- The proxy is `@srbhptl39/mcp-superassistant-proxy`, config at
  `/Users/admin/config.json`, bound to loopback, CORS `*`, **no inbound auth**.
- `~/.mcp-watchdog.sh` restarts the proxy and sanitizer and canary-tests Blender.
  It is a plain zsh loop (ppid 1), not a LaunchAgent, so nothing survives reboot.
- Restart the proxy with `pkill -f mcp-superassistant-proxy` then
  `nohup npx -y @srbhptl39/mcp-superassistant-proxy@latest --config /Users/admin/config.json --outputTransport streamableHttp --timeout 300000`.
- Hermes lives at `~/.hermes` with `state.db`, `response_store.db` and session
  data; it is a separate agent runtime, not part of the MCP stack.

## Servers exposed to browser AIs

| Server | Purpose |
|---|---|
| `filesystem` | read/write/edit/move/search, scoped to `/Users/admin` |
| `shell` | one-shot commands and background processes; audit log at `/Users/admin/mcp/local-shell/audit.log` |
| `blender` | 26 tools; live-scene tools need Blender open with the MCP addon on port 9876, `*_for_cli` tools work headlessly |
| `memory` | this store |
| `Roblox_Studio` | Studio MCP |
| `figma` | Figma developer MCP |

## Conventions

- One-shot commands: `shell.run_command`. Servers/watchers: `shell.start_process`
  then `shell.read_process`.
- Record durable decisions and gotchas with `memory.remember`.
- End a working session with `memory.log_session`, including next steps.
- Do not put secrets in memory. Store the location of a secret, not the value.
