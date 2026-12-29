--!strict
-- The saves of everyone on this server: loads on join, writes every minute, on leaving and on shutdown.

local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Data = require(game.ReplicatedStorage.Shared.Data)
local Save = require(script.Parent.Save)

local TRIES, PAUSE = 10, 6 -- a load is tried for a minute, because the last server may still be writing

export type Session = { save: Data.Save, visit: string, saved: number, written: { [string]: boolean } }

local store: any
local sessions: { [Player]: Session } = {}
local busy: { [string]: boolean } = {} -- visits that load or leave right now; a shutdown waits for them
local closing = false

local Sessions = { all = sessions }

local function now(): number
	return os.time()
end

-- Saves now. "ok" once it is written.
function Sessions.save(player: Player, s: Session): string
	s.saved = os.clock()
	local how = Save.store(store, player.UserId, s.visit, now, s.save, false)
	if how == "lost" and sessions[player] == s then
		sessions[player] = nil -- another server holds the save now
		player:Kick("Your game was opened on another server.")
	end
	return how
end

local function release(player: Player, visit: string, save: Data.Save)
	for _ = 1, 3 do
		if Save.store(store, player.UserId, visit, now, save, true) ~= "error" then
			return
		end
		task.wait(1)
	end
end

local function join(player: Player, ready: (Player, Session) -> ())
	local visit = HttpService:GenerateGUID(false)
	busy[visit] = true
	local how, save
	for try = 1, TRIES do
		how, save = Save.load(store, player.UserId, visit, now)
		if save or how == "newer" or not player.Parent or closing or try == TRIES then
			break
		end
		task.wait(PAUSE)
	end
	if save and (closing or not player.Parent) then
		release(player, visit, save)
	elseif save then
		local s: Session = { save = save, visit = visit, saved = os.clock(), written = {} }
		for _, purchase in save.receipts do
			s.written[purchase] = true
		end
		sessions[player] = s
		task.spawn(ready, player, s)
	elseif player.Parent then
		player:Kick(if how == "locked" then "Your game is still open on another server. Please join again in a few minutes." else "Your save could not be loaded. It is safe, please join again.")
	end
	busy[visit] = nil
end

local function leave(player: Player)
	local s = sessions[player]
	if s then
		sessions[player] = nil
		busy[s.visit] = true
		release(player, s.visit, s.save)
		busy[s.visit] = nil
	end
end

-- `ready` runs once a player's save is there. Studio has a store of its own, so a test never touches real players.
function Sessions.start(ready: (Player, Session) -> ())
	store = DataStoreService:GetDataStore(if RunService:IsStudio() then "PlayersStudio" else "Players")
	Players.PlayerRemoving:Connect(leave)
	game:BindToClose(function()
		closing = true
		for player in table.clone(sessions) do
			task.spawn(leave, player)
		end
		while next(busy) do
			task.wait()
		end
	end)
	Players.PlayerAdded:Connect(function(player)
		join(player, ready)
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(join, player, ready)
	end
	task.spawn(function()
		while true do
			task.wait(1)
			for player, s in table.clone(sessions) do
				if os.clock() - s.saved > Save.EVERY then
					task.spawn(Sessions.save, player, s)
				end
			end
		end
	end)
end

return Sessions
