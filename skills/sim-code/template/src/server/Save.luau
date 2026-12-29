--!strict
-- Reads and writes one save. The lock and the data change in the same UpdateAsync, so only one visit at a time can write it.
-- `store` and `now` are passed in, so tests/save.luau can run this against a store in memory.

local Data = require(game.ReplicatedStorage.Shared.Data)

type Store = { UpdateAsync: (any, string, (any) -> ...any) -> any }

local Save = {
	EVERY = 60, -- seconds between two saves of a player; each one renews the lock
	STALE = 240, -- a lock not renewed for so long belongs to a server that is gone
}

-- The path of the first number that must not be saved (NaN or infinity), nil when all are fine.
local function broken(value: any, path: string): string?
	if typeof(value) == "number" then
		return if value ~= value or math.abs(value) == math.huge then path else nil
	elseif typeof(value) == "table" then
		for key, inner in value do
			local found = broken(inner, `{path}.{key}`)
			if found then
				return found
			end
		end
	end
	return nil
end

local function complete(data: any): Data.Save
	while data.version < Data.VERSION do
		Data.steps[data.version](data)
		data.version += 1
	end
	for name, value in Data.new() :: any do
		if data[name] == nil then
			data[name] = value
		end
	end
	return data
end

-- Takes the lock. "ok" with the save, "locked" while another visit holds it, "newer" for a save of a later version, or "error".
-- Only "ok" may ever be followed by a write.
function Save.load(store: Store, userId: number, visit: string, now: () -> number): (string, Data.Save?)
	local how, save = "error", nil :: Data.Save?
	local ok, problem = pcall(function()
		store:UpdateAsync("p" .. userId, function(old: any)
			how, save = "error", nil -- may run again
			local time = now()
			if old then
				if old.data.version > Data.VERSION then
					how = "newer"
					return nil
				elseif old.lock and old.lock.visit ~= visit and time - old.lock.time < Save.STALE then
					how = "locked"
					return nil
				end
			end
			local data = if old then complete(old.data) else Data.new()
			Data.opened(data, if old then math.max(0, time - data.last) else 0, time)
			data.last = time
			local bad = broken(data, "save")
			assert(not bad, bad)
			how, save = "ok", data
			return { data = data, lock = { visit = visit, time = time } }, { userId }
		end)
	end)
	if not ok then
		warn("load failed: " .. tostring(problem))
		return "error", nil
	end
	return how, save
end

-- Writes the save. `leave` also gives the lock back. "lost" means another visit took over: nothing was written.
function Save.store(store: Store, userId: number, visit: string, now: () -> number, data: Data.Save, leave: boolean): string
	local bad = broken(data, "save")
	if bad then
		warn(`save refused: {bad} is not a finite number`)
		return "error"
	end
	local how = "error"
	local ok, problem = pcall(function()
		store:UpdateAsync("p" .. userId, function(old: any)
			if not (old and old.lock and old.lock.visit == visit) then
				how = "lost"
				return nil
			end
			how = "ok"
			local time = now()
			data.last = time
			return { data = data, lock = if leave then nil else { visit = visit, time = time } }, { userId }
		end)
	end)
	if not ok then
		warn("save failed: " .. tostring(problem))
		return "error"
	end
	return how
end

return Save
