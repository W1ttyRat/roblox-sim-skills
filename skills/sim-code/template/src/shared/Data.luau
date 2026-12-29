--!strict
-- What a player owns, how an old save becomes a new one, and what happens when a save is opened. The game edits this file.

export type Save = {
	version: number,
	money: number,
	receipts: { string }, -- ids of the newest purchases, see Products.grant
	last: number, -- server time of the last write, unix seconds
}

local Data = { VERSION = 1 }

function Data.new(): Save
	return { version = Data.VERSION, money = 0, receipts = {}, last = 0 }
end

-- steps[n] turns a save of version n into version n + 1. Never edit a step that players have run, add the next one.
-- New top level fields need no step: Save fills them from Data.new. A new field inside a table does need one.
Data.steps = {} :: { [number]: (any) -> () }

-- Runs inside the write that takes the lock, so offline income is paid exactly once. It may run again on a fresh copy:
-- change `save` only, no remotes, no waiting. `away` is 0 for a new player and when the clock went back.
function Data.opened(_save: Save, _away: number, _now: number) end

return Data
