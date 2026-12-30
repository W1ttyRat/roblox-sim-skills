"""Finds free sounds in the Creator Store, measures them in the open Studio and writes the chosen ones into src/shared/Sounds.luau. Nothing is uploaded.
Usage: sounds.py search "coin pickup"   shows what the store has, without Studio
       sounds.py find [name ...]        fills the names of art/sounds.json that have no sound yet, or chooses again for the names given
       sounds.py hear [name ...]        plays the chosen sounds one after another in Studio, for the owner
How to write art/sounds.json: see 'Sound' in the skill sim-effects."""
import json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from build import root

API = "https://apis.roblox.com/toolbox-service/v1/"
GROUPS = ("Effects", "Interface", "Ambience", "Music")
FIELDS = {"find", "seconds", "group", "takes", "volume", "loop", "pitch", "vary", "ducks", "not", "ids"}
wishes, chosen = root / "art/sounds.json", root / "art/sounds.found.json"


def get(path, **query):
    for attempt in range(5):
        try:
            ask = urllib.request.Request(f"{API}{path}?{urllib.parse.urlencode(query)}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(ask, timeout=20) as answer:
                return json.load(answer).get("data") or []
        except urllib.error.HTTPError as problem:
            if problem.code != 429 and problem.code < 500:
                sys.exit(f"FAILED: the store answers {problem.code} for {path}")
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(4 * (attempt + 1))  # the store slows down callers that ask a lot
    sys.exit("FAILED: the store does not answer, try again in a minute")


def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def search(texts, group="Effects", ids=(), banned=()):
    """Free sounds for the texts, best name first. Ids given by hand come before all others."""
    want = list(ids)
    for text in texts:
        want += [one["id"] for one in get("marketplace/3", keyword=text, limit=30, sortType=3)]
    want, rows = list(dict.fromkeys(want)), []
    for i in range(0, len(want), 30):
        for one in get("items/details", assetIds=",".join(map(str, want[i:i + 30]))):
            asset, maker = one["asset"], one.get("creator") or {}
            name = asset.get("name") or ""
            if not (one.get("fiatProduct") or {}).get("isFree") or any(b.lower() in name.lower() for b in banned):
                continue
            kind = (asset.get("audioDetails") or {}).get("audioType") or ""
            match = max((len(words(t) & words(name)) / max(1, len(words(t))) for t in texts), default=0)
            wrong = kind == "Music" and group in ("Effects", "Interface") or kind == "SoundEffect" and group == "Music"
            if asset["id"] not in ids and (match <= .5 or wrong):
                continue  # a gunshot for a pickaxe is worse than silence that is reported
            points = 10 * match + 4 * (maker.get("id") == 1)  # 1 is Roblox: licensed and stays
            points += 100 * (asset["id"] in ids)
            rows.append({"id": asset["id"], "name": name, "by": maker.get("name") or "", "points": round(points, 1), "about": " ".join((asset.get("description") or "").split())[:80]})
    return sorted(rows, key=lambda row: -row["points"])


def studio(*steps):
    done = subprocess.run([sys.executable, str(root / "tools/studio.py"), *steps], capture_output=True, text=True, encoding="utf8", env={**os.environ, "MAX": "200000"})
    if done.returncode:
        sys.exit(f"FAILED in Studio: {(done.stdout + done.stderr)[-1500:]}")
    return done.stdout


def measure(ids):
    """Seconds of each sound that this place can load. The store's own length is often wrong, so it is not used."""
    file = root / "build/sounds.lua"
    file.parent.mkdir(exist_ok=True)
    file.write_text(f"""local folder = Instance.new("Folder")
folder.Name = "SoundTest"
folder.Archivable = false
folder.Parent = game:GetService("SoundService")
for _, id in {{ {", ".join(map(str, ids))} }} do
	local sound = Instance.new("Sound")
	sound.Name, sound.SoundId, sound.Volume = tostring(id), "rbxassetid://" .. id, 0
	sound.Parent = folder
end""", encoding="utf8", newline="\n")
    look = """edit:local out = {}
for _, s in game:GetService("SoundService").SoundTest:GetChildren() do if s.IsLoaded then table.insert(out, `<{s.Name} {s.TimeLength}>`) end end
return table.concat(out)"""
    clean = 'edit:for _, f in game:GetService("SoundService"):GetChildren() do if f.Name == "SoundTest" then f:Destroy() end end'
    out = studio("lua", clean, "lua@", str(file), "wait", "5", "lua", look, "wait", "5", "lua", look, "lua", clean)
    return {int(i): float(s) for i, s in re.findall(r"<(\d+) ([\d.e+-]+)>", out)}


def load():
    if not wishes.exists():
        sys.exit("art/sounds.json is missing")
    wish = json.loads(wishes.read_text(encoding="utf8"))
    for name, one in wish.items():
        low, high = one.get("seconds", (0, 0))
        if not name.isidentifier() or set(one) - FIELDS or not (one.get("find") or one.get("ids")) or not 0 <= low < high or one.get("group", "Effects") not in GROUPS:
            sys.exit(f"{name}: needs find or ids, seconds as [least, most], a group of {' '.join(GROUPS)}, and no fields but {' '.join(sorted(FIELDS))}")
    return wish, json.loads(chosen.read_text(encoding="utf8")) if chosen.exists() else {}


def number(n):
    return f"{n:.3f}".rstrip("0").rstrip(".")


def write(wish, have):
    have = {name: have[name] for name in wish if name in have}
    chosen.write_text(json.dumps(have, indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
    lines = []
    for name, takes in have.items():
        one = wish[name]
        steady = one.get("loop") or one.get("group") == "Music"
        lines.append(f"\t{name} = {{ ids = {{ {', '.join(str(t['id']) for t in takes)} }}, group = \"{one.get('group', 'Effects')}\", volume = {number(one.get('volume', .5))}, "
                     f"pitch = {number(one.get('pitch', 1))}, vary = {number(one.get('vary', 0 if steady else .06))}, loop = {str(bool(one.get('loop'))).lower()}, ducks = {str(bool(one.get('ducks'))).lower()} }},\n")
    (root / "src/shared/Sounds.luau").write_text(f"""--!strict
-- Made by tools/sounds.py from art/sounds.json: every sound of the game. Do not edit.
export type Entry = {{ ids: {{ number }}, group: string, volume: number, pitch: number, vary: number, loop: boolean, ducks: boolean }}
return {{
{''.join(lines)}}} :: {{ [string]: Entry }}
""", encoding="utf8", newline="\n")


def find(names):
    wish, have = load()
    if set(names) - set(wish):
        sys.exit(f"not in art/sounds.json: {' '.join(set(names) - set(wish))}")
    rows = {}
    for name in names or [n for n in wish if n not in have]:
        one = wish[name]
        rows[name] = search(one.get("find", []), one.get("group", "Effects"), one.get("ids", []), one.get("not", []))[:12]
    long = measure(sorted({row["id"] for some in rows.values() for row in some})) if any(rows.values()) else {}
    empty = []
    for name, some in rows.items():
        one = wish[name]
        steady = one.get("loop") or one.get("group") == "Music"
        low, high = one["seconds"]
        good = [{**row, "seconds": round(long[row["id"]], 2)} for row in some if low <= long.get(row["id"], -1) <= high and long[row["id"]] > 0]
        takes = good[:one.get("takes", 1 if steady else 3)]
        print(f"{name}: {len(takes)} chosen, {len(some)} tried, {sum(row['id'] in long for row in some)} loaded")
        for row in takes:
            print(f"   {row['id']} {row['seconds']} s  {row['name'][:50]}  by {row['by']}  {row['about']}")
        if takes:
            have[name] = takes
        else:
            have.pop(name, None)
            empty.append(name)
    write(wish, have)
    if empty:
        sys.exit(f"FAILED, still silent: {' '.join(empty)}. Try other words or another length")


def hear(names):
    wish, have = load()
    if set(names) - set(have):
        sys.exit(f"nothing chosen for: {' '.join(set(names) - set(have))}")
    at, lines = 0, []
    for name in names or have:
        for row in have[name]:
            last = min(row["seconds"], 6)
            lines.append(f"{{ {at:.1f}, {last:.1f}, {row['id']}, {number(wish[name].get('volume', .5))} }}")
            print(f"{at:5.1f} s  {name}  {row['name'][:50]}")
            at += last + .6
    file = root / "build/hear.lua"
    file.parent.mkdir(exist_ok=True)
    file.write_text(f"""for _, one in {{ {", ".join(lines)} }} do
	local sound = Instance.new("Sound")
	sound.Archivable, sound.SoundId, sound.Volume = false, "rbxassetid://" .. one[3], one[4]
	sound.Parent = game:GetService("SoundService")
	task.delay(one[1] + 2, function() sound:Play() end) -- two seconds to load
	task.delay(one[1] + one[2] + 2, function() sound:Destroy() end)
end""", encoding="utf8", newline="\n")
    studio("lua@", str(file))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    command, *rest = sys.argv[1:] or [""]
    if command == "search" and rest:
        for row in search([" ".join(rest)])[:20]:
            print(f"{row['points']:5} {row['id']:>16}  {row['name'][:55]}  by {row['by']}  {row['about']}")
    elif command in ("find", "hear"):
        {"find": find, "hear": hear}[command](rest)
    else:
        sys.exit(__doc__)
