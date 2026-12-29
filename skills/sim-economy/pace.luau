-- Plays the economy with the game's own modules and prints when things happen: copy to tests/pace.luau, run py tools/check.py pace
-- src/shared/Economy.luau must offer:
--   rate(save): number            expected money per second of an active player: main action and passive income together
--   options(save): { { name, price, buy = function(save), goal = true? } }   everything that can be bought now.
--                                 `goal` marks what is bought for its own sake (a new zone, a rebirth) and not for the rate
-- shortcut: one greedy player who never pauses. Model luck and play sessions once the real numbers depend on them.
local Data = require(game.ReplicatedStorage.Shared.Data)
local Economy = require(game.ReplicatedStorage.Shared.Economy)

local HOURS = 10
local FIRST_BUY, LONGEST_WAIT_HOUR_ONE = 30, 180 -- seconds; take both from DESIGN.md
local TARGETS = {} -- { ["zone 2"] = { 5 * 60, 12 * 60 } }: earliest and latest second of the first purchase with this name

local function copy(value)
	if type(value) ~= "table" then return value end
	local new = {}
	for key, inner in value do new[key] = copy(inner) end
	return new
end
local function span(s) return if s < 60 then string.format("%.0f s", s) elseif s < 3600 then string.format("%.1f min", s / 60) else string.format("%.1f h", s / 3600) end

local save, time, first, buys, longest, wall = Data.new(), 0, {}, 0, 0, nil
local firstBuy
while time < HOURS * 3600 do
	local rate, best, score = Economy.rate(save), nil, math.huge
	assert(rate > 0, "nothing is earned at " .. span(time))
	assert(rate < 1e200, "runaway: the rate grows faster than the prices, see " .. span(time))
	for _, option in Economy.options(save) do
		local wait = math.max(0, option.price - save.money) / rate
		local worth = wait -- a goal is as good as it is near
		if not option.goal then
			local after = copy(save)
			option.buy(after)
			local gain = Economy.rate(after) - rate
			worth = if gain > 0 then wait + option.price / gain else math.huge -- time until it has paid for itself
		end
		if worth < score then
			best, score = option, worth
		end
	end
	if not best then
		wall = time
		break
	end
	local wait = math.max(0, best.price - save.money) / rate
	time += wait
	save.money += wait * rate - best.price
	best.buy(save)
	buys += 1
	firstBuy = firstBuy or time
	if time <= 3600 then longest = math.max(longest, wait) end
	if not first[best.name] then
		first[best.name] = time
		print(string.format("%-10s %-24s waited %s", span(time), best.name, span(wait)))
	end
	if buys > 20000 then break end
end
print(`{buys} purchases, first after {span(firstBuy or 0)}, longest wait in the first hour {span(longest)}` .. (if wall then `, nothing left to buy after {span(wall)}` else ""))
assert(firstBuy and firstBuy <= FIRST_BUY, "the first purchase comes too late")
assert(longest <= LONGEST_WAIT_HOUR_ONE, "a wait in the first hour is too long")
for name, target in TARGETS do
	assert(first[name] and first[name] >= target[1] and first[name] <= target[2], `{name}: {if first[name] then span(first[name]) else "never"}, wanted {span(target[1])} to {span(target[2])}`)
end
