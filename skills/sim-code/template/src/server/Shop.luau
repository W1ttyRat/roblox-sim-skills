--!strict
-- Purchases for Robux. The one ProcessReceipt of the game: a purchase counts as given only once the save that holds it is written.
-- Also asks Roblox which passes a player owns and whether paid random items are allowed for them.

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local PolicyService = game:GetService("PolicyService")
local Products = require(game.ReplicatedStorage.Shared.Products)
local Sessions = require(script.Parent.Sessions)

local WAIT = 60 -- seconds a receipt waits for the save of a player who has just joined
local TRIES, PAUSE = 6, 5 -- for questions to Roblox; the pause grows
local LONGEST = 60 -- seconds between two questions about a pass

local Shop = {}

-- Asks until Roblox answers, or with `bought` until it says yes: right after a purchase it may still say no.
-- A failed call means unknown: it neither gives the pass nor takes it away.
local function ask(player: Player, pass: Products.Product, bought: boolean, changed: (Player) -> ())
	local try = 0
	while player.Parent do
		try += 1
		local ok, owned = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, pass.id)
		if ok and (owned or not bought) then
			if player:GetAttribute(pass.key) ~= owned then
				player:SetAttribute(pass.key, owned)
				changed(player)
			end
			return
		elseif ok and try >= TRIES then
			warn("a pass was bought, but Roblox does not confirm it")
			return
		end
		task.wait(math.min(PAUSE * try, LONGEST))
	end
end

-- The attribute Restricted is true until Roblox has said that paid random items are allowed for this player.
local function policy(player: Player)
	player:SetAttribute("Restricted", true)
	for try = 1, TRIES do
		local ok, answer = pcall(PolicyService.GetPolicyInfoForPlayerAsync, PolicyService, player)
		if ok then
			player:SetAttribute("Restricted", answer.ArePaidRandomItemsRestricted ~= false)
			return
		end
		task.wait(PAUSE * try)
		if not player.Parent then
			return
		end
	end
	warn("no policy for a player, so nothing random is sold to them")
end

-- Call for every player who joins.
function Shop.join(player: Player, changed: (Player) -> ())
	task.spawn(policy, player)
	for _, pass in Products.list do
		if pass.pass and pass.id ~= 0 then
			task.spawn(ask, player, pass, false, changed)
		end
	end
end

-- `changed` shows the player what is different now.
function Shop.start(changed: (Player) -> ())
	MarketplaceService.ProcessReceipt = function(receipt)
		local product, player = Products.byId[receipt.ProductId], Players:GetPlayerByUserId(receipt.PlayerId)
		if not product or not player then
			return Enum.ProductPurchaseDecision.NotProcessedYet
		end
		local start = os.clock()
		while not Sessions.all[player] and player.Parent and os.clock() - start < WAIT do
			task.wait(0.5)
		end
		local s = Sessions.all[player]
		if not s then
			return Enum.ProductPurchaseDecision.NotProcessedYet -- Roblox asks again
		end
		if not s.written[receipt.PurchaseId] then
			if Products.grant(s.save, product, receipt.PurchaseId, os.time()) then
				changed(player)
			end
			if Sessions.save(player, s) ~= "ok" then
				return Enum.ProductPurchaseDecision.NotProcessedYet -- the id is in the save, so the next try only writes
			end
			s.written[receipt.PurchaseId] = true
		end
		return Enum.ProductPurchaseDecision.PurchaseGranted
	end
	-- The client could fake this signal, so it only leads to a question.
	MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, id, purchased)
		local pass = Products.passById[id]
		if purchased and pass then
			ask(player, pass, true, changed)
		end
	end)
end

return Shop
