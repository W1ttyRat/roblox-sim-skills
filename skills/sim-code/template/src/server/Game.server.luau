--!strict
-- Starts the server side and connects the parts. The rules of the game belong in modules of their own.

local Remotes = require(game.ReplicatedStorage.Shared.Remotes)
local Sessions = require(script.Parent.Sessions)
local Shop = require(script.Parent.Shop)

local function show(player: Player)
	local s = Sessions.all[player]
	if s then
		local save = table.clone(s.save) :: any
		save.receipts = nil
		Remotes.get("State"):FireClient(player, save)
	end
end

Shop.start(show)
Sessions.start(function(player)
	Shop.join(player, show)
	show(player)
end)
