import json, pathlib
EX = pathlib.Path(__file__).parent.parent / "examples"
LOCAL_JSON = ["claude-desktop.json", "claude-code.json", "gemini-cli.json",
              "muse.json", "windsurf.json", "copilot-mcp-config.json", "cursor.json"]

def test_local_json_examples_parse_and_point_at_bridge_client():
    for name in LOCAL_JSON:
        data = json.loads((EX / name).read_text())
        entry = data["mcpServers"]["logic-studio-bridge"]
        assert entry["command"] == "python3"
        assert entry["args"][-1] == "client" and entry["args"][0].endswith("bridge.py")

def test_vscode_editor_format_uses_servers_key():
    data = json.loads((EX / "vscode-mcp.json").read_text())
    entry = data["servers"]["logic-studio-bridge"]
    assert entry["type"] == "stdio" and entry["args"][-1] == "client"

def test_remote_templates_are_placeholders_without_token():
    for name in ["chatgpt-cloud.json", "perplexity-remote.json"]:
        text = (EX / name).read_text()
        json.loads(text)
        assert "YOUR" in text and "bridge-token" not in text

def test_toml_examples_parse():
    try:
        import tomllib
    except ModuleNotFoundError:
        return  # Python < 3.11; shape checked by eye / vendor docs
    for name in ["codex.toml", "chatgpt-desktop.toml"]:
        data = tomllib.loads((EX / name).read_text())
        entry = data["mcp_servers"]["logic-studio-bridge"]
        assert entry["command"] == "python3" and entry["args"][-1] == "client"

def test_no_secrets_in_examples_or_docs():
    root = EX.parent
    for p in list(EX.iterdir()) + list((root / "docs").iterdir()) + [root / "README.md"]:
        if p.is_file():
            text = p.read_text(errors="ignore")
            assert ".bridge-token" not in text or "never" in text.lower()
