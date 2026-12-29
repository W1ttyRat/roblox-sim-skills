-- Stand-ins for Roblox, so that modules without parts and screens run in the plain luau program. tools/check.py puts SOURCES and TEST above.
-- A test gets: game, require, task, services (add stand-ins by name), clock (seconds; task.wait moves it) and finish(), which runs all that waits.
local clock = { now = 1e9 }
local waiting = {}
local function start(thread, ...)
	local ok, problem = coroutine.resume(thread, ...)
	if not ok then
		error(debug.traceback(thread, tostring(problem)), 0)
	end
end
local task = {}
function task.wait(seconds)
	local from = clock.now
	table.insert(waiting, { at = from + math.max(seconds or 0, 1 / 60), thread = coroutine.running() })
	coroutine.yield()
	return clock.now - from
end
function task.spawn(what, ...)
	local thread = if type(what) == "thread" then what else coroutine.create(what)
	start(thread, ...)
	return thread
end
function task.delay(seconds, what, ...)
	local args = table.pack(...)
	return task.spawn(function()
		task.wait(seconds)
		what(table.unpack(args, 1, args.n))
	end)
end
function task.defer(what, ...)
	return task.delay(0, what, ...)
end
-- Runs what waits, in order of time, for so many seconds of the made-up clock.
local function finish(seconds)
	local stop = clock.now + (seconds or 0)
	while true do
		local first
		for i, one in waiting do
			if one.at <= stop and (not first or one.at < waiting[first].at) then
				first = i
			end
		end
		if not first then
			break
		end
		local one = table.remove(waiting, first)
		clock.now = math.max(clock.now, one.at)
		start(one.thread)
	end
	clock.now = stop
end

local services, nodes, loaded = {}, {}, {}
local game = { JobId = "test" }
function game:GetService(name)
	return services[name] or nodes[name] or error("the test has no service " .. name, 2)
end
local function node(path)
	if not nodes[path] then
		local up, name = string.match(path, "^(.*)/([^/]+)$")
		nodes[path] = { Name = name or path, path = path }
		if up then
			nodes[path].Parent = node(up)
			node(up)[name] = nodes[path]
		else
			game[path] = nodes[path]
		end
	end
	return nodes[path]
end

local env
local function require(module)
	if not loaded[module] then
		assert(module.source, "no module " .. tostring(module.path))
		local run = assert(loadstring(module.source, module.path))
		setfenv(run, setmetatable({ script = module }, { __index = env }))
		loaded[module] = table.pack(run())
	end
	return loaded[module][1]
end
env = setmetatable({
	game = game, require = require, task = task, services = services, clock = clock, finish = finish, typeof = typeof or type,
	warn = function(...) print("warn:", ...) end,
	os = setmetatable({ clock = function() return clock.now end, time = function() return math.floor(clock.now) end }, { __index = os }),
	Enum = setmetatable({}, { __index = function(_, kind) return setmetatable({}, { __index = function(_, name) return `{kind}.{name}` end }) end }),
}, { __index = getfenv() })
for _, one in SOURCES do
	node(one[1]).source = one[2]
end
local run = assert(loadstring(TEST, "test"))
setfenv(run, env)
task.spawn(run)
