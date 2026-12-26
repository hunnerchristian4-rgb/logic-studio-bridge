# Client setup — every major AI

Every **local** client runs the same stdio command; only the config file and
its shape differ:

```
python3 /path/to/logic-studio-bridge/bridge.py client
```

Replace `/path/to` with the real absolute path (GUI apps often have a minimal
`PATH`; if `python3` isn't found, use the absolute path from `which python3`).
Start the host first (`python3 bridge.py host`, leave it running, Logic open),
add **one** client at a time — the host serves a single authenticated client
and answers `BUSY` to a second. First test in any client:
“Call logic_system health, then list tracks.”

**Verification status, honestly:** Gemini.app is verified live. The other
local configs below follow each vendor's documented MCP format (checked
2026-12-26) but have not each been live-tested against Logic here — if a menu
label differs, your app version moved; the config shapes are the stable part.

## Local (stdio) clients

### Gemini.app (macOS)
UI only, no file. See [`examples/gemini-app.md`](../examples/gemini-app.md).
The verified-live setup; the sandbox is why the bridge exists.

### Gemini CLI
Merge [`examples/gemini-cli.json`](../examples/gemini-cli.json) into
`~/.gemini/settings.json` (user) or `.gemini/settings.json` (project), or:
```bash
gemini mcp add -s user logic-studio-bridge python3 /path/to/logic-studio-bridge/bridge.py client
gemini mcp list   # then /mcp inside a session
```
Note: `-s user` matters — default scope is project. Local servers only
connect in a trusted folder. (Google has been migrating individual accounts
from Gemini CLI to Antigravity CLI, which imports these MCP entries; if your
account moved, add the same `mcpServers` entry there.)

### ChatGPT desktop app
Shares MCP config with Codex. Either in-app — Settings → MCP servers →
Add server → **STDIO**, name `logic-studio-bridge`, command `python3`,
args `/path/to/logic-studio-bridge/bridge.py client`, Save → Restart — or
merge [`examples/chatgpt-desktop.toml`](../examples/chatgpt-desktop.toml)
into `~/.codex/config.toml`. Type `/mcp` in the composer to check.
This is the desktop app on your Mac only; ChatGPT on the web/mobile cannot
see this config (see Cloud, below).

### Claude Desktop
Merge [`examples/claude-desktop.json`](../examples/claude-desktop.json) into
`~/Library/Application Support/Claude/claude_desktop_config.json`, restart
Claude. (Team/Enterprise admins may restrict local MCP servers.)

### Claude Code
```bash
claude mcp add --scope user logic-studio-bridge -- python3 /path/to/logic-studio-bridge/bridge.py client
claude mcp list   # then /mcp inside a session
```
`--scope user` = all your projects (`~/.claude.json`); `--scope project`
writes a shareable `.mcp.json` — its shape is
[`examples/claude-code.json`](../examples/claude-code.json). Don't commit a
machine-specific absolute path you don't mean to share.

### Muse
Add the stdio command in Muse's MCP/connector settings using the
[`examples/muse.json`](../examples/muse.json) shape, on the machine where
the bridge host runs. If Muse runs elsewhere (e.g. a VM), it cannot reach
your Mac's loopback — run the client on the Mac itself (e.g. over your own
Tailscale/SSH) so `bridge.py client` still talks to `127.0.0.1` there.
Never forward port 18763 to make a remote Muse reach it.

### Codex (CLI + IDE extension)
```bash
codex mcp add logic-studio-bridge -- python3 /path/to/logic-studio-bridge/bridge.py client
codex mcp list
```
or merge [`examples/codex.toml`](../examples/codex.toml) into
`~/.codex/config.toml` (project scope: `.codex/config.toml`, trusted
projects only). Same file the ChatGPT desktop app reads — add once.
Note Codex sandboxing: the client process only needs loopback TCP, no
Accessibility/CoreMIDI; if your Codex sandbox blocks local network/process
spawning, allow the `bridge.py client` command rather than widening the
whole sandbox.

### Cursor
Merge [`examples/cursor.json`](../examples/cursor.json) into
`~/.cursor/mcp.json` (global) or `.cursor/mcp.json` (project), then check
Customize → MCPs and enable it. Cursor cloud agents do **not** read your
local `mcp.json` — local bridge = local Cursor only.

### Windsurf (now Devin Desktop)
Merge [`examples/windsurf.json`](../examples/windsurf.json) into the MCP
config file the app opens for you (Cascade/Devin panel → Open MCP config
file). Paths have moved across versions: current builds use
`~/.config/devin/mcp_config.json`; older Windsurf used
`~/.codeium/windsurf/mcp_config.json` — use whichever your build opens,
then refresh the MCP list in the panel. Stdio shape is the same
`mcpServers` block either way.

### VS Code / GitHub Copilot
Two formats exist; use the one your VS Code reads:
- **Portable Copilot format (current, recommended):**
  [`examples/copilot-mcp-config.json`](../examples/copilot-mcp-config.json)
  → `~/.copilot/mcp-config.json` (user, shared with Copilot CLI) or
  `.mcp.json` at the workspace root. Top-level key `mcpServers`.
- **Editor-managed format (older / Local harness):**
  [`examples/vscode-mcp.json`](../examples/vscode-mcp.json) →
  `.vscode/mcp.json` or the user-profile `mcp.json`
  (Command Palette → `MCP: Open User Configuration`). Top-level key is
  `servers` and each entry needs `"type": "stdio"` — pasting an
  `mcpServers` block here is silently ignored.
Or Command Palette → `MCP: Add Server` → Command (stdio) and enter the
command. Tools appear in Copilot Chat agent mode; accept the trust prompt
(workspace configs inherit Workspace Trust). Org policy may disable MCP.

## Cloud clients — read this before trying (ChatGPT web, Perplexity)

**Honest limit:** ChatGPT on the web/mobile and Perplexity connect to MCP
servers **from their cloud**. They cannot run a local stdio command, cannot
reach `127.0.0.1` on your Mac, and do not read any config file above. There
is no config you can paste to change that. The only routes are ones where
**you** put an authenticated endpoint in front of the bridge:

1. **ChatGPT — OpenAI Secure MCP Tunnel (preferred for ChatGPT).** OpenAI's
   `tunnel-client` runs on your Mac, makes outbound-only HTTPS to OpenAI,
   and can launch a stdio MCP command — point it at
   `python3 /path/to/logic-studio-bridge/bridge.py client`. Then in ChatGPT
   on the web: Plugins → Add custom MCP server → Connection: **Tunnel** →
   pick the tunnel / enter its `tunnel_id`. Requires the tunnel set up in
   OpenAI's platform settings and a plan/workspace that allows custom MCP
   servers (full write actions are plan-gated; check your plan). Template:
   [`examples/chatgpt-cloud.json`](../examples/chatgpt-cloud.json).
2. **Your own HTTPS proxy (ChatGPT web or Perplexity).** Run a
   stdio→Streamable-HTTP MCP proxy (e.g. `mcp-proxy`, Supergateway) wrapping
   `bridge.py client`, behind **your** authenticated HTTPS endpoint
   (OAuth, or API key, or Cloudflare Access), and register that URL:
   - ChatGPT web: Plugins → Add custom MCP server → Server URL
     `https://your-proxy.example.com/mcp`, authentication OAuth (ChatGPT
     can't send a custom API-key header).
   - Perplexity (Pro/Max/Enterprise): Plugins → Add custom → Add MCP
     connector → Remote → name + `https://your-proxy.example.com/mcp`,
     Advanced: Transport **Streamable HTTP**, Authentication **OAuth** or
     **API Key** (or Cloudflare Access). Template:
     [`examples/perplexity-remote.json`](../examples/perplexity-remote.json).
     Perplexity's Mac app likewise doesn't take local stdio servers.

Security rules for either route — non-negotiable:
- **Never expose port 18763** (or the host) to the internet or LAN. The
  proxy/tunnel talks to `bridge.py client` locally; the bridge token never
  leaves the Mac and never goes in a cloud config.
- The proxy endpoint must require real auth (OAuth/API key/Access) — an
  unauthenticated public URL is remote control of your Logic session for
  anyone who finds it. The bridge allowlist still applies behind it, but
  that's a seatbelt, not a lock.
- One client at a time still applies (`BUSY`); a cloud client holding the
  bridge blocks your local ones until it disconnects.
- You own the tunnel/proxy's security and uptime; this repo ships neither
  and neither route is live-tested here.

If that sounds like more machinery than it's worth: it is, for most people.
Use a local client above — same tools, no tunnel.
