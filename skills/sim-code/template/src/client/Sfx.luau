--!strict
-- Plays the sounds of Sounds.luau by name: other takes and pitch each time, volume per group for the settings, music steps back for big moments.

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local Sounds = require(ReplicatedStorage.Shared.Sounds)

local TOGETHER = 0.04 -- seconds in which the same sound plays only once, or twenty coins become a bang
local PATIENCE = 5 -- seconds a sound may take to load
local DUCK = 0.3 -- of the music that is left under a big sound

local groups: { [string]: SoundGroup } = {}
for _, name in { "Effects", "Interface", "Ambience", "Music" } do
	local group = Instance.new("SoundGroup")
	group.Name = name
	group.Parent = SoundService
	groups[name] = group
end

local levels: { [string]: number } = {}
local lastTake: { [string]: number } = {}
local lastTime: { [string]: number } = {}
local ducking = 0

local function musicVolume(): number
	return (levels.Music or 1) * (if ducking > 0 then DUCK else 1)
end

local function duck(by: number)
	ducking += by
	TweenService:Create(groups.Music, TweenInfo.new(if ducking > 0 then 0.1 else 0.5), { Volume = musicVolume() }):Play()
end

local Sfx = {}

-- Volume of a group from a slider, 0 to 1. Squared, because ears hear it that way.
function Sfx.setVolume(name: string, slider: number)
	levels[name] = math.clamp(slider, 0, 1) ^ 2
	groups[name].Volume = if name == "Music" then musicVolume() else levels[name]
end

-- Plays a sound at a part or attachment, or flat without one. Pitch multiplies, for a rising row of hits. Stop a loop by destroying what comes back.
function Sfx.play(name: string, where: Instance?, pitch: number?): Sound?
	local entry = Sounds[name]
	if not entry then
		warn("no sound " .. name)
		return nil
	end
	local now = os.clock()
	if not entry.loop and now - (lastTime[name] or -1) < TOGETHER then
		return nil
	end
	lastTime[name] = now
	local count, take = #entry.ids, 1
	if count > 1 then
		local before = lastTake[name]
		take = if before then (before - 1 + math.random(1, count - 1)) % count + 1 else math.random(1, count) -- never the same twice
		lastTake[name] = take
	end
	local sound = Instance.new("Sound")
	sound.Name = name
	sound.SoundId = "rbxassetid://" .. entry.ids[take]
	sound.Volume = entry.volume
	sound.PlaybackSpeed = entry.pitch * (pitch or 1) * (1 + (math.random() * 2 - 1) * entry.vary)
	sound.Looped = entry.loop
	sound.SoundGroup = groups[entry.group]
	sound.Parent = where or SoundService
	if entry.ducks then
		duck(1)
		sound.Destroying:Once(function()
			duck(-1)
		end)
	end
	sound.Ended:Once(function()
		sound:Destroy()
	end)
	sound:Play()
	-- a sound that cannot load never ends, and would hold the music down for good
	task.delay(PATIENCE, function()
		if not sound.IsLoaded then
			sound:Destroy()
		end
	end)
	return sound
end

-- Loads all sounds, so that the first hit is not late. Waits, so call it in its own thread.
function Sfx.preload()
	local list = {}
	for _, entry in Sounds do
		for _, id in entry.ids do
			local sound = Instance.new("Sound")
			sound.SoundId = "rbxassetid://" .. id
			table.insert(list, sound)
		end
	end
	ContentProvider:PreloadAsync(list)
	for _, sound in list do
		sound:Destroy()
	end
end

return Sfx
