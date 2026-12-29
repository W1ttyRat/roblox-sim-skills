"""Packs src/ into build/Game.rbxlx, a place that Roblox Studio opens directly, and writes sourcemap.json for the type checker."""
import json, pathlib
from xml.sax.saxutils import escape

root = pathlib.Path(__file__).resolve().parent.parent
# folder in src -> path in the game, with the class of every step
HOMES = {
    "first": [("ReplicatedFirst", "ReplicatedFirst")],
    "shared": [("ReplicatedStorage", "ReplicatedStorage"), ("Folder", "Shared")],
    "server": [("ServerScriptService", "ServerScriptService")],
    "client": [("StarterPlayer", "StarterPlayer"), ("StarterPlayerScripts", "StarterPlayerScripts")],
    "character": [("StarterPlayer", "StarterPlayer"), ("StarterCharacterScripts", "StarterCharacterScripts")],
}


def scripts():
    """Every script as (path of (class, name) steps in the game, file)."""
    for side, home in HOMES.items():
        for file in sorted((root / "src" / side).rglob("*.luau")):
            *folders, name = file.relative_to(root / "src" / side).parts
            kind = "Script" if name.endswith(".server.luau") else "LocalScript" if name.endswith(".client.luau") else "ModuleScript"
            yield home + [("Folder", f) for f in folders] + [(kind, name.split(".")[0])], file


def tree():
    top = {"name": "game", "className": "DataModel", "children": [{"name": "Workspace", "className": "Workspace", "children": []}]}
    for path, file in scripts():
        node = top
        for kind, name in path:
            found = next((c for c in node["children"] if c["name"] == name), None)
            if not found:
                found = {"name": name, "className": kind, "children": []}
                node["children"].append(found)
            node = found
        if "filePaths" in node:
            raise SystemExit(f"two scripts with one name: {file} and {node['filePaths'][0]}")
        node["filePaths"] = [file.relative_to(root).as_posix()]
    return top


def xml(node):
    source = ""
    if "filePaths" in node:
        text = (root / node["filePaths"][0]).read_text(encoding="utf8").replace("]]>", "]]]]><![CDATA[>")
        source = f'<ProtectedString name="Source"><![CDATA[{text}]]></ProtectedString>'
    inside = "".join(map(xml, node["children"]))
    return f'<Item class="{node["className"]}" referent="R{id(node)}"><Properties><string name="Name">{escape(node["name"])}</string>{source}</Properties>{inside}</Item>\n'


if __name__ == "__main__":
    top = tree()
    (root / "sourcemap.json").write_text(json.dumps(top), encoding="utf8")
    out = root / "build" / "Game.rbxlx"
    out.parent.mkdir(exist_ok=True)
    out.write_text('<roblox version="4">\n' + "".join(map(xml, top["children"])) + "</roblox>\n", encoding="utf8")
    print("built", out, out.stat().st_size, "bytes")
