# Examples

One file per client. Local files are merge-ready (replace `/path/to` with the
real absolute path); the two `*-cloud` / `*-remote` files are **templates**
for an authenticated proxy/tunnel you run yourself — see
[`../docs/clients.md`](../docs/clients.md) for where each file goes and the
honest cloud limits. No file here contains or needs the bridge token.

| File | Client | Goes in |
|---|---|---|
| `gemini-app.md` | Gemini.app (macOS) | App UI: Settings → Local MCP servers |
| `gemini-cli.json` | Gemini CLI | `~/.gemini/settings.json` |
| `chatgpt-desktop.toml` | ChatGPT desktop app | `~/.codex/config.toml` (shared with Codex) |
| `chatgpt-cloud.json` | ChatGPT web/mobile | Template: Plugins → Add custom MCP server (tunnel/HTTPS proxy only) |
| `claude-desktop.json` | Claude Desktop | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| `claude-code.json` | Claude Code | `.mcp.json` (project scope) or `claude mcp add --scope user …` |
| `muse.json` | Muse | Muse MCP/connector settings (on the Mac) |
| `codex.toml` | Codex CLI + IDE | `~/.codex/config.toml` |
| `cursor.json` | Cursor | `~/.cursor/mcp.json` or `.cursor/mcp.json` |
| `windsurf.json` | Windsurf / Devin Desktop | `~/.config/devin/mcp_config.json` (older: `~/.codeium/windsurf/mcp_config.json`) |
| `vscode-mcp.json` | VS Code (editor format) | `.vscode/mcp.json` — key `servers`, `"type": "stdio"` |
| `copilot-mcp-config.json` | VS Code Copilot / Copilot CLI | `~/.copilot/mcp-config.json` or workspace `.mcp.json` — key `mcpServers` |
| `perplexity-remote.json` | Perplexity | Template: Plugins → Add custom → Add MCP connector → Remote (HTTPS proxy only) |
