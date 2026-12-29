--!strict
-- Everything sold for Robux and what a purchase does to a save. The owner creates the products and sets the prices on Roblox.
-- While an id is 0 the thing cannot be bought. No price belongs in the code, the window asks Roblox for it.

local Data = require(script.Parent.Data)

export type Product = {
	id: number, -- of the developer product or the game pass, 0 while there is none
	key: string, -- of a pass also the attribute of the Player: true, false, or nil while nobody knows
	name: string,
	text: string, -- the effect in numbers
	pass: boolean, -- bought once and kept by Roblox; its benefit is applied live and never saved
	give: ((save: Data.Save, now: number) -> ())?, -- developer products only
}

local list: { Product } = {
	{ id = 0, key = "moneyPass", name = "2x Money Forever", text = "Everything earns double", pass = true },
	{ id = 0, key = "moneySmall", name = "Small Money Pack", text = "+1,000 money", pass = false, give = function(save)
		save.money += 1000
	end },
}

local RECEIPTS = 50 -- purchase ids kept in a save

local Products = { list = list, byId = {} :: { [number]: Product }, passById = {} :: { [number]: Product } }
for _, one in list do
	if one.id ~= 0 then
		local ids = if one.pass then Products.passById else Products.byId
		ids[one.id] = one
	end
end

-- Gives a purchase and notes its id in the same save. False when this purchase was given before.
function Products.grant(save: Data.Save, product: Product, purchase: string, now: number): boolean
	if not product.give or table.find(save.receipts, purchase) then
		return false
	end
	product.give(save, now)
	table.insert(save.receipts, purchase)
	if #save.receipts > RECEIPTS then
		table.remove(save.receipts, 1)
	end
	return true
end

return Products
