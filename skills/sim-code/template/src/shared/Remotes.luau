--!strict
-- Every message between client and server. This list is the contract: say who sends it, the arguments, and what it means.
-- The client only says what it wants. The server decides amounts, prices, luck and results.

local EVENTS = {
	-- client to server
	"Buy", -- (upgrade: string)
	-- server to client
	"State", -- owner: (save: Data.Save)  without `receipts`
}

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Remotes = {}

local folder: Instance
if RunService:IsRunning() then
	if RunService:IsServer() then
		folder = Instance.new("Folder")
		folder.Name = "Events"
		for _, name in EVENTS do
			local remote = Instance.new("RemoteEvent")
			remote.Name = name
			remote.Parent = folder
		end
		folder.Parent = script.Parent
	else
		folder = script.Parent:WaitForChild("Events")
	end
end

function Remotes.get(name: string): RemoteEvent
	assert(table.find(EVENTS, name), "no remote " .. name)
	return folder:WaitForChild(name) :: RemoteEvent
end

-- Server: listens with a limit per player and second. What comes above the limit is dropped.
-- The handler must still check the type and range of every argument.
function Remotes.on(name: string, perSecond: number, handler: (player: Player, ...any) -> ())
	local left: { [Player]: { tokens: number, time: number } } = {}
	Remotes.get(name).OnServerEvent:Connect(function(player, ...)
		local now = os.clock()
		local bucket = left[player] or { tokens = perSecond, time = now }
		bucket.tokens = math.min(perSecond, bucket.tokens + (now - bucket.time) * perSecond)
		bucket.time = now
		left[player] = bucket
		if bucket.tokens >= 1 then
			bucket.tokens -= 1
			handler(player, ...)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		left[player] = nil
	end)
end

-- True for a real number between low and high. NaN, infinity and everything that is no number fail.
function Remotes.number(value: any, low: number, high: number): boolean
	return typeof(value) == "number" and value >= low and value <= high and math.abs(value) < math.huge
end

return Remotes
