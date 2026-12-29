"""Puts the scripts from src into the open place in Studio (Edit). The place keeps the models, the repository keeps the code.
Marks its scripts with the attribute FromRepo and removes marked ones whose file is gone. Other scripts are not touched."""
import json, subprocess, sys
from build import root, scripts

book = root / "assets.json"
text = json.dumps(json.loads(book.read_text(encoding="utf8")) if book.exists() else {}, separators=(",", ":"))
(root / "src/shared/Assets.luau").write_text(
    f'-- Made by tools/sync.py from assets.json: the ids of our uploaded files.\nreturn game:GetService("HttpService"):JSONDecode([[{text}]]) :: {{ [string]: string }}\n', encoding="utf8", newline="\n")

out = ["""local n, kept = 0, {}
local function put(path, class, source)
	local parent = game:GetService(path[1])
	for i = 2, #path - 1 do
		local f = parent:FindFirstChild(path[i])
		if not f then f = Instance.new("Folder") f.Name = path[i] f.Parent = parent end
		parent = f
	end
	local s = parent:FindFirstChild(path[#path])
	if s and s.ClassName ~= class then s:Destroy() s = nil end
	if not s then s = Instance.new(class) s.Name = path[#path] s.Parent = parent end
	if s.Source ~= source then s.Source = source n += 1 end
	s:SetAttribute("FromRepo", true)
	kept[s] = true
end"""]
for path, file in scripts():
    source = file.read_text(encoding="utf8")
    if "]====]" in source:
        sys.exit(f"{file} contains ]====]")
    names = "{" + ", ".join(json.dumps(name) for _, name in path) + "}"
    out.append(f"put({names}, '{path[-1][0]}', [====[\n{source}]====])")
out.append("""local gone = 0
for _, name in { "ReplicatedFirst", "ReplicatedStorage", "ServerScriptService", "StarterPlayer" } do
	for _, s in game:GetService(name):GetDescendants() do
		if s:IsA("LuaSourceContainer") and s:GetAttribute("FromRepo") and not kept[s] then s:Destroy() gone += 1 end
	end
end
return n .. " scripts changed, " .. gone .. " removed\"""")
file = root / "build" / "sync.lua"
file.parent.mkdir(exist_ok=True)
file.write_text("\n".join(out), encoding="utf8", newline="\n")
sys.exit(subprocess.run([sys.executable, str(root / "tools/studio.py"), "lua@", str(file)]).returncode)
