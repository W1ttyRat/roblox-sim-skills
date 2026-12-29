"""Uploads pictures through the open Studio and writes their ids into assets.json. Uploads are permanent on the account, so ask the owner first.
Usage: upload.py icons/coin fx/smoke ... (paths below art, without .png). The path is the key in assets.json."""
import functools, http.server, json, os, re, subprocess, sys, threading
from build import root

quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=root / "art"))  # Studio fetches the files from here
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/"
out = subprocess.run([sys.executable, str(root / "tools/studio.py"), "upload_image", json.dumps({"imagePaths": [f"{base}{n}.png" for n in sys.argv[1:]]})],
                     capture_output=True, text=True, encoding="utf8", env={**os.environ, "MAX": "100000"}).stdout
file = root / "assets.json"
book = json.loads(file.read_text(encoding="utf8")) if file.exists() else {}
missing = []
for name in sys.argv[1:]:
    found = re.search(re.escape(f"{base}{name}.png") + r'":\s*"(rbxassetid://\d+)', out)
    if found:
        book[name] = found[1]
    else:
        missing.append(name)
file.write_text(json.dumps(dict(sorted(book.items())), indent=1) + "\n", encoding="utf8", newline="\n")
print("uploaded", len(sys.argv) - 1 - len(missing))
if missing:
    sys.exit(f"FAILED {missing}: {out[:600]}")
