"""Drives an open Roblox Studio through its own MCP server. Works only on the place whose id stands in place.json.
Usage: studio.py <tool> '<json>' [<tool> '<json>' ...]
  wait '3'                          pauses for seconds
  lua 'edit|server|client: code'    runs Luau
  lua@ 'file'                       runs a Luau file in Edit
  schema '"tool"'                   prints the arguments of a tool, schema 'null' the names of all
Pictures are saved to build/shots. The environment variable MAX sets how much text is printed."""
import base64, glob, json, os, pathlib, queue, subprocess, sys, threading, time

root = pathlib.Path(__file__).resolve().parent.parent
shots = root / "build" / "shots"
PLACE = json.loads((root / "place.json").read_text())["place"]
if not isinstance(PLACE, int) or PLACE <= 0:
    sys.exit("REFUSED: place.json must hold this game's own place id")
found = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Roblox\Versions\version-*\StudioMCP.exe"))
if not found:
    sys.exit("StudioMCP.exe not found: update Roblox Studio and turn on its MCP server")
server = subprocess.Popen([max(found, key=os.path.getmtime)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
lines, count = queue.Queue(), 0
threading.Thread(target=lambda: [lines.put(line) for line in server.stdout], daemon=True).start()


def send(message):
    server.stdin.write((json.dumps({"jsonrpc": "2.0", **message}) + "\n").encode())
    server.stdin.flush()


def ask(method, params):
    global count
    count += 1
    send({"id": count, "method": method, "params": params})
    while True:
        answer = json.loads(lines.get(timeout=45))
        if answer.get("id") == count:
            return answer.get("result", answer)


def studio():
    for _ in range(20):
        text = ask("tools/call", {"name": "list_roblox_studios", "arguments": {}})["content"][0]["text"]
        ours = [s for s in json.loads(text)["studios"] if s.get("placeId") == PLACE]
        if ours:
            return ours[0]["id"]
        time.sleep(0.5)
    sys.exit(f"REFUSED: place {PLACE} is not open in Studio")


failed = False
try:
    ask("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "game-tools", "version": "1"}})
    send({"method": "notifications/initialized"})
    for tool, text in zip(sys.argv[1::2], sys.argv[2::2]):
        if tool == "wait":
            time.sleep(float(text))
            continue
        if tool == "schema":
            every = ask("tools/list", {})["tools"]
            print(json.dumps([t for t in every if t["name"] == json.loads(text)], indent=1)[:5000] if json.loads(text) else " ".join(t["name"] for t in every))
            continue
        if tool == "lua@":
            tool, text = "lua", "edit:" + pathlib.Path(text).read_text(encoding="utf8")
        if tool == "lua":
            where, code = text.split(":", 1)
            tool, args = "execute_luau", {"code": code, "datamodel_type": where.strip().capitalize()}
        else:
            args = json.loads(text)
        result = ask("tools/call", {"name": tool, "arguments": {**args, "studio_id": studio()}})
        failed = failed or bool(result.get("isError") or result.get("error"))
        for part in result.get("content", [result]):
            if part.get("type") == "image":
                shots.mkdir(parents=True, exist_ok=True)
                file = shots / f"{int(time.time() * 1000)}.{part.get('mimeType', 'image/png').split('/')[-1]}"
                file.write_bytes(base64.b64decode(part["data"]))
                print(tool, "->", file, flush=True)
            else:
                print(tool, "->", part.get("text", json.dumps(part))[:int(os.environ.get("MAX", 6000))], flush=True)
finally:
    server.kill()
sys.exit(1 if failed else 0)
