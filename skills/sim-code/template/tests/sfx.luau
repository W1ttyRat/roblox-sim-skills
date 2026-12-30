-- Checks the sound player with made-up sounds: py tools/check.py sfx
local function event()
	local one = { list = {} }
	function one:Once(run) table.insert(self.list, run) end
	function one:fire() local list = self.list self.list = {} for _, run in list do run() end end
	return one
end
local groups = {}
Instance = { new = function(class)
	if class == "SoundGroup" then
		table.insert(groups, {})
		return groups[#groups]
	end
	local made = { ClassName = class, IsLoaded = true, Ended = event(), Destroying = event() }
	function made:Play() self.playing = true end
	function made:Destroy() self.Destroying:fire() end
	return made
end }
TweenInfo = { new = function() end }
services.SoundService, services.ContentProvider = { Name = "SoundService" }, {}
services.TweenService = { Create = function(_, what, _, goal)
	return { Play = function() for key, value in goal do what[key] = value end end }
end }
local Sounds = require(game.ReplicatedStorage.Shared.Sounds)
local function entry(ids, more)
	local one = { ids = ids, group = "Effects", volume = 0.5, pitch = 1, vary = 0.06, loop = false, ducks = false }
	for key, value in more or {} do one[key] = value end
	return one
end
Sounds.testHit, Sounds.testOne, Sounds.testBig = entry({ 1, 2, 3 }), entry({ 9 }, { vary = 0 }), entry({ 7 }, { ducks = true })
local Sfx = require(game.StarterPlayer.StarterPlayerScripts.Sfx)

local before, seen = nil, {}
for _ = 1, 500 do
	clock.now += 1
	local sound = Sfx.play("testHit")
	assert(sound.playing and sound.SoundId ~= before, "the same take twice in a row")
	assert(math.abs(sound.PlaybackSpeed - 1) <= 0.0601)
	before, seen[sound.SoundId] = sound.SoundId, true
end
assert(seen["rbxassetid://1"] and seen["rbxassetid://2"] and seen["rbxassetid://3"], "a take never plays")

assert(math.abs(Sfx.play("testOne", nil, 1.5).PlaybackSpeed - 1.5) < 1e-6)
assert(Sfx.play("testOne") == nil, "the same sound twice in one moment")

-- Music steps back while a big sound plays, and comes back only after the last one
local music
for _, group in groups do if group.Name == "Music" then music = group end end
Sfx.setVolume("Music", 0.5)
assert(music.Volume == 0.25)
local first = Sfx.play("testBig")
clock.now += 1
local second = Sfx.play("testBig")
assert(math.abs(music.Volume - 0.075) < 1e-6, "music did not step back")
first:Destroy()
assert(music.Volume < 0.1, "music came back too early")
second.Ended:fire()
assert(music.Volume == 0.25, "music did not come back")

-- A sound that cannot load gives the music back
clock.now += 1
Sfx.play("testBig").IsLoaded = false
assert(music.Volume < 0.1, "music did not step back")
finish(6)
assert(music.Volume == 0.25, "a broken sound holds the music down")

-- Loops at several places may start in one moment
Sounds.testHum = entry({ 5 }, { loop = true })
assert(Sfx.play("testHum") and Sfx.play("testHum"), "the second loop stays silent")
print("sounds ok")
