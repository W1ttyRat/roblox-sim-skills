"""Checks the code without Studio: syntax, types against the Roblox API, and every file in tests/. Takes seconds, so run it after each change.
Needs luau-compile, luau, luau-lsp and globalTypes.d.luau in the folder of the environment variable LUAU_TOOLS, or in ~/.luau-tools.
Usage: check.py [name of one test]"""
import json, os, pathlib, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from build import root, scripts, tree

box = pathlib.Path(os.environ.get("LUAU_TOOLS", pathlib.Path.home() / ".luau-tools"))


def tool(name):
    found = shutil.which(name, path=str(box)) or shutil.which(name)
    if not found:
        sys.exit(f"{name} not found in {box}. See 'Tools' in the sim-code skill.")
    return found


def run(what, *command):
    done = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf8", timeout=300)
    text = (done.stdout + done.stderr).strip()
    print(f"{'ok    ' if done.returncode == 0 else 'FAILED'} {what}" + (f"\n{text[-4000:]}" if text and (done.returncode or what.startswith("test")) else ""), flush=True)
    return done.returncode == 0


def long(text):
    level = "=" * 6
    assert f"]{level}]" not in text
    return f"[{level}[\n{text}]{level}]"


def bundle(test):
    """One file for the plain luau program: the stand-ins for Roblox, all scripts as text, then the test."""
    sources = ",\n".join("{ " + json.dumps("/".join(n for _, n in path)) + ", " + long(file.read_text(encoding="utf8")) + " }" for path, file in scripts())
    file = root / "build" / f"test_{test.stem}.luau"
    file.parent.mkdir(exist_ok=True)
    prelude = (root / "tools/prelude.luau").read_text(encoding="utf8")
    file.write_text(f"local SOURCES = {{\n{sources}\n}}\nlocal TEST = {long(test.read_text(encoding='utf8'))}\n{prelude}", encoding="utf8", newline="\n")
    return str(file)


files = [str(file) for _, file in scripts()]
(root / "sourcemap.json").write_text(json.dumps(tree()), encoding="utf8")
tests = [t for t in sorted((root / "tests").glob("*.luau")) if len(sys.argv) < 2 or t.stem == sys.argv[1]]
if not tests:
    sys.exit("no such test")
jobs = [("syntax", tool("luau-compile"), "--null", *files),
        ("types", tool("luau-lsp"), "analyze", f"--definitions=@roblox={box / 'globalTypes.d.luau'}", "--sourcemap=sourcemap.json", *files)]
jobs += [(f"test {t.stem}", tool("luau"), bundle(t)) for t in tests]
with ThreadPoolExecutor(4) as pool:
    good = list(pool.map(lambda job: run(*job), jobs))
sys.exit(0 if all(good) else 1)
