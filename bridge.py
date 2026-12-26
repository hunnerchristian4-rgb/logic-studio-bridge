#!/usr/bin/env python3
"""Logic Studio Bridge v2 — loopback-only relay to a Logic Pro MCP backend.

The host runs in the logged-in user's normal session, with the OS permissions
the user has granted it. The Gemini-side client is an ordinary stdio MCP
connector and never attempts to initialize CoreMIDI or Accessibility itself.
No permissions, sandbox flags, or system configuration are modified here.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import socketserver
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOKEN = Path(os.environ.get("LOGIC_BRIDGE_TOKEN", ROOT / ".bridge-token"))
BACKEND = Path(os.environ.get("LOGIC_BRIDGE_BACKEND", Path.home() / "daw-mcps/logic-pro-mcp/.venv/bin/logic-pro-mcp"))
HOST = "127.0.0.1"
PORT = int(os.environ.get("LOGIC_BRIDGE_PORT", "18763"))
MAX_LINE = 8 * 1024 * 1024

# Explicit capabilities: no shell, raw keyboard/OSC, upload, arbitrary file
# access, project close/open, destructive deletion, or unsolicited recording.
ALLOWED = {
    "logic_system": {"health", "permissions", "app", "windows", "ax_dump", "ax_find", "menu", "key_map", "midi_ports"},
    "logic_project": {"info", "new", "import_midi", "dismiss", "bounce", "save", "undo", "redo"},
    "logic_tracks": {"list", "select", "mute", "solo", "arm", "monitor", "set_volume", "set_pan", "set_color", "get_color", "create_instrument", "create_audio", "create_drummer", "create_external_midi", "rename", "palette"},
    "logic_transport": {"state", "play", "stop", "record", "go_to_beginning", "rewind", "fast_forward", "toggle_cycle", "toggle_count_in", "toggle_metronome", "set_tempo", "set_key_signature", "goto"},
    "logic_plugins": {"insert", "load_patch", "load_drum_kit", "open", "move", "describe", "get", "set", "switch", "preset", "windows", "close"},
    "logic_midi": {"note", "chord", "sequence", "cc", "program", "pitch_bend", "aftertouch", "ports"},
    "logic_export": {"bounce", "options", "dismiss"},
}
RESOURCES = {"logic://health", "logic://transport", "logic://tracks", "logic://app", "logic://markers", "logic://mixer", "logic://regions"}
METHODS = {"initialize", "ping", "tools/list", "tools/call", "resources/list", "resources/read", "resources/templates/list", "prompts/list", "notifications/initialized", "notifications/cancelled", "notifications/progress"}


def token(create: bool = False) -> str:
    if create:
        try:
            fd = os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        except FileExistsError:
            pass
        else:
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_hex(32))
    if TOKEN.is_symlink() or not TOKEN.is_file():
        raise RuntimeError("Start the native host first; its private token file is missing or unsafe.")
    if TOKEN.stat().st_uid != os.getuid() or TOKEN.stat().st_mode & 0o077:
        raise RuntimeError("Token file must be owned by your user and have mode 0600.")
    value = TOKEN.read_text().strip()
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise RuntimeError("Invalid token file; stop the host and recreate its token.")
    return value


def encode(obj: dict) -> bytes:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"


def decode(line: bytes) -> dict:
    if not line.endswith(b"\n") or len(line) > MAX_LINE:
        raise ValueError("Invalid or oversized MCP line")
    obj = json.loads(line)
    if not isinstance(obj, dict) or obj.get("jsonrpc") != "2.0":
        raise ValueError("Expected one JSON-RPC 2.0 message")
    return obj


def permitted(msg: dict) -> bool:
    method = msg.get("method")
    if method not in METHODS:
        return False
    params = msg.get("params", {})
    if not isinstance(params, dict):
        return False
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments", {})
        action = args.get("action") if isinstance(args, dict) else None
        return isinstance(name, str) and isinstance(action, str) and action in ALLOWED.get(name, set())
    if method == "resources/read":
        uri = params.get("uri")
        return isinstance(uri, str) and uri in RESOURCES
    return True


def filter_result(msg: dict, request: str | None) -> dict:
    result = msg.get("result")
    if not isinstance(result, dict):
        return msg
    if request == "tools/list":
        result["tools"] = [t for t in result.get("tools", []) if t.get("name") in ALLOWED]
        for t in result["tools"]:
            action = t.get("inputSchema", {}).get("properties", {}).get("action", {})
            if isinstance(action.get("enum"), list):
                action["enum"] = [v for v in action["enum"] if v in ALLOWED[t["name"]]]
            t["description"] = (t.get("description", "") + "\nLocal bridge: use only listed actions. Recording and edits require the user's request; verify readback.").strip()
    elif request == "resources/list":
        result["resources"] = [r for r in result.get("resources", []) if r.get("uri") in RESOURCES]
    elif request == "initialize":
        result["instructions"] = (result.get("instructions", "") + "\nScoped local Logic bridge: call health first. Never bypass denied controls; record only when explicitly asked.").strip()
    return msg


class Relay(socketserver.StreamRequestHandler):
    """Authenticate one connection, then forward safe JSON-RPC to Logic MCP."""
    def handle(self) -> None:
        self.request.settimeout(8)
        try:
            candidate = self.rfile.readline(128).decode("ascii").strip()
        except (OSError, UnicodeError):
            return
        if not secrets.compare_digest(candidate, self.server.bridge_token):
            self.wfile.write(b"DENIED\n")
            return
        if not self.server.active.acquire(blocking=False):
            self.wfile.write(b"BUSY\n")
            return
        child = None
        write_lock = threading.Lock()
        pending_lock = threading.Lock()
        pending = {}
        try:
            env = dict(os.environ)
            env.pop("LOGIC_MCP_INSPECT_ONLY", None)
            child = subprocess.Popen([str(BACKEND)], cwd=BACKEND.parents[2], env=env,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            self.wfile.write(b"OK\n")
            self.request.settimeout(None)
            print("Client connected (authenticated).", flush=True)

            def reply(obj):
                with write_lock:
                    self.wfile.write(encode(obj))
                    self.wfile.flush()

            def incoming():
                try:
                    while line := self.rfile.readline(MAX_LINE + 1):
                        msg = decode(line)
                        if not permitted(msg):
                            if "id" in msg:
                                reply({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32602, "message": "Action not in the explicitly scoped Logic bridge"}})
                            continue
                        if "id" in msg:
                            with pending_lock:
                                pending[json.dumps(msg["id"])] = msg.get("method")
                        child.stdin.write(encode(msg))
                        child.stdin.flush()
                except (OSError, ValueError, BrokenPipeError):
                    pass
                finally:
                    try:
                        child.stdin.close()
                    except OSError:
                        pass
                    if child is not None and child.poll() is None:
                        child.terminate()

            reader = threading.Thread(target=incoming, daemon=True)
            reader.start()
            while line := child.stdout.readline(MAX_LINE + 1):
                try:
                    msg = decode(line)
                except (ValueError, UnicodeError):
                    print("Discarded invalid backend protocol line.", file=sys.stderr)
                    continue
                method = None
                if "id" in msg:
                    with pending_lock:
                        method = pending.pop(json.dumps(msg["id"]), None)
                reply(filter_result(msg, method))
        except (OSError, ValueError) as exc:
            print(f"Relay closed: {exc}", file=sys.stderr)
        finally:
            if child is not None and child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
            self.server.active.release()
            print("Client disconnected.", flush=True)


class LocalServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def host():
    if not BACKEND.is_file() or not os.access(BACKEND, os.X_OK):
        raise RuntimeError(f"Installed Logic MCP not found: {BACKEND}")
    secret = token(create=True)
    with LocalServer((HOST, PORT), Relay) as server:
        server.active = threading.Lock()
        server.bridge_token = secret
        print(f"Logic bridge listening ONLY on {HOST}:{PORT}.", flush=True)
        print("Leave this Terminal window open. Stop with Control-C. No internet access is required.", flush=True)
        server.serve_forever()


def connect():
    s = socket.create_connection((HOST, PORT), timeout=8)
    stream = s.makefile("rb")
    try:
        s.sendall(token().encode("ascii") + b"\n")
        status = stream.readline(128)
        if status != b"OK\n":
            raise RuntimeError(f"Local Logic host refused connection: {status.decode(errors='replace').strip()}")
        s.settimeout(None)
        return s, stream
    except BaseException:
        stream.close()
        s.close()
        raise


def client():
    s, stream = connect()

    def upstream():
        try:
            while line := sys.stdin.buffer.readline(MAX_LINE + 1):
                s.sendall(line)
        except OSError:
            pass
        finally:
            try:
                s.shutdown(socket.SHUT_WR)
            except OSError:
                pass

    threading.Thread(target=upstream, daemon=True).start()
    try:
        while line := stream.readline(MAX_LINE + 1):
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()
    finally:
        stream.close()
        s.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("host", "client"))
    args = parser.parse_args()
    try:
        (host if args.mode == "host" else client)()
    except KeyboardInterrupt:
        pass
    except (OSError, RuntimeError) as exc:
        print(f"Logic bridge: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
