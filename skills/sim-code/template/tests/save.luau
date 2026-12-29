-- Checks saves, visits and purchases against a store in memory: py tools/check.py save
local Data = require(game.ReplicatedStorage.Shared.Data)
local Products = require(game.ReplicatedStorage.Shared.Products)
local Save = require(game.ServerScriptService.Save)
local function now() return clock.now end

local function copy(value)
	if type(value) ~= "table" then return value end
	local new = {}
	for key, inner in value do new[key] = copy(inner) end
	return new
end

-- Like a data store: values are copied, nil from the function writes nothing, and the function may run more than once.
local kept, down, delay = {}, false, 0
local store = {}
function store:UpdateAsync(key, change)
	if delay > 0 then task.wait(delay) end
	if down then error("store is down") end
	change(copy(kept[key]))
	local new, ids = change(copy(kept[key]))
	if new ~= nil then
		assert(#ids == 1 and key == "p" .. ids[1], "the user id must go with every write")
		kept[key] = copy(new)
	end
end

-- One visit at a time
local how, a = Save.load(store, 1, "A", now)
assert(how == "ok" and a.money == 0)
a.money = 50
assert(Save.load(store, 1, "B", now) == "locked")
assert(Save.store(store, 1, "B", now, Data.new(), true) == "lost" and kept.p1.data.money == 0)
assert(Save.store(store, 1, "A", now, a, true) == "ok")
local how2, b = Save.load(store, 1, "B", now)
assert(how2 == "ok" and b.money == 50)
assert(Save.store(store, 1, "A", now, Data.new(), true) == "lost" and kept.p1.data.money == 50, "a late write overwrote a newer visit")

-- A server that died gives the lock back after a while
clock.now += Save.STALE - 1
assert(Save.load(store, 1, "C", now) == "locked")
clock.now += 1
assert(Save.load(store, 1, "C", now) == "ok")

-- Nothing broken or newer is written over a good save
for _, bad in { 0 / 0, math.huge, -math.huge } do
	b.money = bad
	assert(Save.store(store, 1, "C", now, b, false) == "error" and kept.p1.data.money == 50)
end
down = true
local how3, none = Save.load(store, 1, "C", now)
assert(how3 == "error" and none == nil)
down = false
kept.p2 = { data = { version = Data.VERSION + 1 } }
assert(Save.load(store, 2, "A", now) == "newer")

-- An old save runs through every step once and gets new fields; time away is given once
local steps, opened, version = Data.steps, Data.opened, Data.VERSION
Data.VERSION, Data.steps = 3, { function(data) data.money += 1 end, function(data) data.money *= 10 end }
local aways = {}
Data.opened = function(_, away) table.insert(aways, away) end
kept.p3 = { data = { version = 1, money = 4, last = clock.now - 100 } }
local _, old = Save.load(store, 3, "A", now)
assert(old.version == 3 and old.money == 50 and #old.receipts == 0 and aways[#aways] == 100)
Save.load(store, 3, "A", now)
assert(kept.p3.data.money == 50 and aways[#aways] == 0, "away time was given twice")
kept.p3.data.last = clock.now + 500
Save.load(store, 3, "A", now)
assert(aways[#aways] == 0, "a clock that went back gives nothing")
Data.steps, Data.opened, Data.VERSION = steps, opened, version

-- Now whole servers: join, shutdown and receipts
local function signal()
	local list = {}
	return { Connect = function(_, what) table.insert(list, what) end, fire = function(...) for _, what in list do task.spawn(what, ...) end end }
end
local here = {}
local players = { PlayerAdded = signal(), PlayerRemoving = signal(), GetPlayers = function() return {} end, GetPlayerByUserId = function(_, id) return here[id] end }
services.Players = players
services.RunService = { IsStudio = function() return true end }
services.HttpService = { GenerateGUID = function() return tostring(math.random()) end }
services.DataStoreService = { GetDataStore = function(_, name) assert(name == "PlayersStudio") return store end }
services.PolicyService = { GetPolicyInfoForPlayerAsync = function() return { ArePaidRandomItemsRestricted = false } end }
local market = { PromptGamePassPurchaseFinished = signal(), UserOwnsGamePassAsync = function() return true end }
services.MarketplaceService = market
local close
function game:BindToClose(what) close = what end
local function person(id)
	local p = { UserId = id, Parent = true, attributes = {} }
	function p:Kick(why) p.kicked = why end
	function p:SetAttribute(name, value) p.attributes[name] = value end
	function p:GetAttribute(name) return p.attributes[name] end
	return p
end
local function enter(p) here[p.UserId] = p players.PlayerAdded.fire(p) end
local function exit(p) p.Parent = nil here[p.UserId] = nil players.PlayerRemoving.fire(p) end

local pack = { id = 7, key = "pack", name = "", text = "", pass = false, give = function(save) save.money += 1000 end }
Products.byId[7] = pack
local Sessions, Shop = require(game.ServerScriptService.Sessions), require(game.ServerScriptService.Shop)
Shop.start(function() end)
Sessions.start(function(p) Shop.join(p, function() end) end)

local p = person(10)
enter(p)
finish(1)
assert(Sessions.all[p] and p.attributes.Restricted == false)
Sessions.all[p].save.money = 5
delay = 2 -- the store is slow: a quick rejoin must wait for the last write
exit(p)
local q = person(10)
enter(q)
finish(20)
assert(Sessions.all[q] and Sessions.all[q].save.money == 5, "a quick rejoin lost progress")
delay = 0

-- A receipt is granted once, and only when it is written
local receipt, answer = { ProductId = 7, PlayerId = 10, PurchaseId = "one" }, nil
local function buy() answer = nil task.spawn(function() answer = market.ProcessReceipt(receipt) end) finish(1) return answer end
down = true
assert(buy() == "ProductPurchaseDecision.NotProcessedYet")
down = false
for _ = 1, 2 do
	assert(buy() == "ProductPurchaseDecision.PurchaseGranted" and kept.p10.data.money == 1005, "paid out twice or not at all")
end
exit(q)
finish(1)
local r = person(10)
enter(r)
finish(1)
assert(buy() == "ProductPurchaseDecision.PurchaseGranted" and Sessions.all[r].save.money == 1005, "paid out again after a rejoin")

-- Autosave, then a shutdown writes everyone, also somebody who is still loading
Sessions.all[r].save.money = 2000
finish(Save.EVERY + 3)
assert(kept.p10.data.money == 2000 and kept.p10.lock)
Sessions.all[r].save.money = 3000
delay = 1
local late, done = person(11), false
enter(late)
task.spawn(function() close() done = true end)
finish(10)
assert(done and kept.p10.data.money == 3000 and not kept.p10.lock and kept.p11 and not kept.p11.lock, "a shutdown lost a save or kept a lock")

print("save: all passed")
