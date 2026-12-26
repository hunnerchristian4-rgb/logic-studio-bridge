# Logic Studio Bridge v2

Loopback-only, token-authenticated relay that lets sandboxed AI clients control Logic Pro on macOS through a [logic-pro-mcp](https://github.com/rosasynthesiz/logic-pro-mcp) backend, without the client itself needing Accessibility/CoreMIDI permissions.

**Why:** Gemini.app (and other sandboxed MCP hosts) can't drive Logic directly — the sandbox blocks Accessibility/CoreMIDI for stdio servers. The bridge host runs in your normal logged-in session with permissions you granted; clients connect as ordinary stdio MCP connectors and only ever talk to `127.0.0.1`.

## Security model
- Binds **127.0.0.1 only**, port 18763 (`LOGIC_BRIDGE_PORT` to change). No internet exposure.
- Per-install random token in `.bridge-token` (mode 0600, created on first host start, never committed — see `.gitignore`).
- **Allowlist, not blocklist:** only listed tools/actions/resources pass (transport, tracks, plugins, MIDI notes, project save/bounce, health). No shell, no arbitrary file access, no project delete/close, no raw keyboard/OSC.
- One authenticated client at a time (`BUSY` otherwise); 8 MB line cap; JSON-RPC 2.0 only.

## Install
Requirements: macOS, Logic Pro (or Creator Studio), Python 3.10+, a logic-pro-mcp backend install.

```bash
git clone https://github.com/hunnerchristian4-rgb/logic-studio-bridge
cd logic-studio-bridge
# backend (once):
git clone https://github.com/rosasynthesiz/logic-pro-mcp ~/daw-mcps/logic-pro-mcp
cd ~/daw-mcps/logic-pro-mcp && uv sync   # or pip install -e .
# grant Accessibility + Automation to your Terminal / the host python in
# System Settings > Privacy & Security, then start the host:
python3 bridge.py host        # leave running; Ctrl-C stops
```
Backend elsewhere? `LOGIC_BRIDGE_BACKEND=/path/to/logic-pro-mcp python3 bridge.py host`

## Connect a client
Every **local** client runs the same stdio command: `python3 /path/to/logic-studio-bridge/bridge.py client`
(absolute path; start the host first). Full per-client steps: [docs/clients.md](docs/clients.md).

| Client | Transport | Config location | Example | Status |
|---|---|---|---|---|
| Gemini.app (macOS) | stdio | Settings → Local MCP servers (UI) | [gemini-app.md](examples/gemini-app.md) | ✅ verified live |
| Gemini CLI | stdio | `~/.gemini/settings.json` | [gemini-cli.json](examples/gemini-cli.json) | config documented |
| ChatGPT desktop app | stdio | `~/.codex/config.toml` (shared with Codex) or Settings → MCP servers | [chatgpt-desktop.toml](examples/chatgpt-desktop.toml) | config documented |
| ChatGPT web/mobile | remote only | Plugins → Add custom MCP server | [chatgpt-cloud.json](examples/chatgpt-cloud.json) (template) | ⚠️ tunnel/proxy required, see below |
| Claude Desktop | stdio | `~/Library/Application Support/Claude/claude_desktop_config.json` | [claude-desktop.json](examples/claude-desktop.json) | config documented |
| Claude Code | stdio | `claude mcp add --scope user …` or `.mcp.json` | [claude-code.json](examples/claude-code.json) | config documented |
| Muse | stdio | Muse MCP/connector settings (on the Mac) | [muse.json](examples/muse.json) | config documented |
| Codex (CLI + IDE) | stdio | `~/.codex/config.toml` | [codex.toml](examples/codex.toml) | config documented |
| Cursor | stdio | `~/.cursor/mcp.json` or `.cursor/mcp.json` | [cursor.json](examples/cursor.json) | config documented |
| Windsurf / Devin Desktop | stdio | `~/.config/devin/mcp_config.json` (older: `~/.codeium/windsurf/`) | [windsurf.json](examples/windsurf.json) | config documented |
| VS Code / Copilot | stdio | `~/.copilot/mcp-config.json` (current) or `.vscode/mcp.json` (editor format) | [copilot-mcp-config.json](examples/copilot-mcp-config.json) · [vscode-mcp.json](examples/vscode-mcp.json) | config documented |
| Perplexity | remote only | Plugins → Add custom → Add MCP connector → Remote | [perplexity-remote.json](examples/perplexity-remote.json) (template) | ⚠️ HTTPS proxy required, see below |

"Config documented" = follows the vendor's documented MCP format (checked
2026-12-26), not yet live-tested against Logic here. One client at a time —
the host answers `BUSY` to a second.

**Cloud honesty:** ChatGPT on the web/mobile and Perplexity connect from
their cloud; they cannot run local stdio or reach your Mac's loopback, and
no pasted config changes that. The only routes are OpenAI's Secure MCP
Tunnel (ChatGPT) or your own authenticated HTTPS stdio→HTTP proxy in front
of `bridge.py client` — never expose port 18763, never put the bridge token
in a cloud config. Details and security rules: [docs/clients.md](docs/clients.md#cloud-clients--read-this-before-trying-chatgpt-web-perplexity).

## Use
Open Logic, start the host, then ask your client: “Call logic_system health, then list tracks.” Recording/edits happen only when you ask; verify readback after changes.

## Tests
```bash
python3 -m pytest tests/ -q   # allowlist, framing, tools/list filtering, example configs parse
```

MIT licensed. Not affiliated with Apple, Google, Anthropic, OpenAI, Meta, Perplexity, Cursor, Windsurf/Devin, or Microsoft/GitHub.
