# Gemini.app (macOS) — local MCP server

No config file to merge; add it in the app UI. This is the setup the bridge
was built for and the one verified live (track select, plugin open/set,
slot reorder).

1. Start the host first: `python3 /path/to/logic-studio-bridge/bridge.py host`
2. Gemini.app → Settings → Local MCP servers → Add.
3. Fill in:
   - **Name:** `logic-studio-bridge`
   - **Command:** `python3`
   - **Args:** `/path/to/logic-studio-bridge/bridge.py` then `client`
     (two separate args if the UI splits them; absolute path required)
4. Save / enable, then ask: “Call logic_system health, then list tracks.”

Why the bridge exists: Gemini.app's sandbox blocks Accessibility/CoreMIDI
for stdio servers it spawns, so a direct Logic MCP fails there. The bridge
client needs no such permissions — it only talks to `127.0.0.1:18763`; the
host (your Terminal session, with permissions you granted) drives Logic.
