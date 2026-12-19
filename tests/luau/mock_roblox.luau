-- A small stand-in for the Roblox API, enough to run a generated build script and the
-- RGVFX Play module under the plain Luau CLI with a virtual clock. Test-only.
--
-- The test concatenates: this file, the build script and the Play module (each wrapped
-- in a function), then a scenario. Everything is a local so the wrapped code sees it.

local NOW = 0
local STEP = 1 / 60

local os = { clock = function()
	return NOW
end }

-- ------------------------------------------------------------------ value types
local Vector3 = {}
local Vector3MT = {}
Vector3MT.__index = function(self, key)
	if key == "Magnitude" then
		return math.sqrt(self.X * self.X + self.Y * self.Y + self.Z * self.Z)
	end
	if key == "Unit" then
		local m = math.sqrt(self.X * self.X + self.Y * self.Y + self.Z * self.Z)
		return setmetatable({ X = self.X / m, Y = self.Y / m, Z = self.Z / m, __type = "Vector3" }, Vector3MT)
	end
	return Vector3MT[key]
end
function Vector3.new(x, y, z)
	return setmetatable({ X = x or 0, Y = y or 0, Z = z or 0, __type = "Vector3" }, Vector3MT)
end
Vector3MT.__add = function(a, b)
	return Vector3.new(a.X + b.X, a.Y + b.Y, a.Z + b.Z)
end
Vector3MT.__sub = function(a, b)
	return Vector3.new(a.X - b.X, a.Y - b.Y, a.Z - b.Z)
end
Vector3MT.__mul = function(a, b)
	if type(b) == "number" then
		return Vector3.new(a.X * b, a.Y * b, a.Z * b)
	end
	return Vector3.new(b.X * a, b.Y * a, b.Z * a)
end
Vector3MT.__eq = function(a, b)
	return a.X == b.X and a.Y == b.Y and a.Z == b.Z
end
Vector3MT.__div = function(a, b)
	return Vector3.new(a.X / b, a.Y / b, a.Z / b)
end
function Vector3MT.Cross(self, o)
	return Vector3.new(self.Y * o.Z - self.Z * o.Y, self.Z * o.X - self.X * o.Z, self.X * o.Y - self.Y * o.X)
end
function Vector3MT.Lerp(self, goal, alpha)
	return self + (goal - self) * alpha
end
Vector3.zero = Vector3.new(0, 0, 0)

-- Rotation is not modelled: every CFrame is a position (plus the point it looks at).
local CFrame = {}
local CFrameMT = {}
CFrameMT.__index = CFrameMT
function CFrame.new(x, y, z)
	return setmetatable({ Position = Vector3.new(x, y, z), __type = "CFrame" }, CFrameMT)
end
function CFrame.fromMatrix(position, right)
	return setmetatable({ Position = position, Right = right, __type = "CFrame" }, CFrameMT)
end
function CFrame.lookAt(position, target)
	return setmetatable({ Position = position, LookTarget = target, __type = "CFrame" }, CFrameMT)
end
CFrameMT.__mul = function(a, b)
	return setmetatable({ Position = a.Position + b.Position, LookTarget = a.LookTarget, __type = "CFrame" }, CFrameMT)
end
function CFrame.Angles(_x, _y, _z)
	return CFrame.new(0, 0, 0)
end
function CFrameMT.Inverse(self)
	return setmetatable({ Position = Vector3.new(0, 0, 0) - self.Position, LookTarget = self.LookTarget,
		__type = "CFrame" }, CFrameMT)
end
function CFrameMT.PointToWorldSpace(self, point)
	return self.Position + point
end

local Color3 = {}
function Color3.new(r, g, b)
	return { R = r or 0, G = g or 0, B = b or 0, __type = "Color3" }
end
function Color3.fromHex(hex)
	return { Hex = hex, __type = "Color3" }
end

local function passthrough(typeName)
	return { new = function(...)
		return { args = { ... }, __type = typeName }
	end }
end
local Vector2 = { new = function(x, y)
	return { X = x, Y = y, __type = "Vector2" }
end }
local UDim2 = { fromScale = function(x, y)
	return { X = x, Y = y, __type = "UDim2" }
end }
local NumberSequence = passthrough("NumberSequence")
local NumberSequenceKeypoint = passthrough("NumberSequenceKeypoint")
local ColorSequence = passthrough("ColorSequence")
local ColorSequenceKeypoint = passthrough("ColorSequenceKeypoint")
local Content = { fromUri = function(uri)
	return { Uri = uri, __type = "Content" }
end }
local NumberRange = { new = function(min, max)
	return { Min = min, Max = max or min, __type = "NumberRange" }
end }
local TweenInfo = { new = function(time)
	return { Time = time or 1, __type = "TweenInfo" }
end }
local Random = { new = function()
	return { NextNumber = function(_, a, b)
		return (a + b) / 2
	end }
end }

local Enum = setmetatable({}, { __index = function(enums, enumName)
	local items = setmetatable({}, { __index = function(self, itemName)
		local item = { Name = itemName, EnumType = enumName, Value = 0, __type = "EnumItem" }
		rawset(self, itemName, item)
		return item
	end })
	rawset(enums, enumName, items)
	return items
end })

local function typeof(value)
	if type(value) == "table" then
		return rawget(value, "__type") or "table"
	end
	return type(value)
end

-- ------------------------------------------------------------------ scheduler
local queue = {}
local renderSteps = {}
local LOG = { emits = {}, created = {}, errors = {} }

local task = {}
function task.delay(seconds, fn, ...)
	table.insert(queue, { at = NOW + math.max(seconds or 0, 0), fn = fn, args = { ... } })
end
function task.spawn(fn, ...)
	local ok, err = pcall(fn, ...)
	if not ok then
		table.insert(LOG.errors, tostring(err))
	end
end

-- Advances the virtual clock in 60 Hz frames: due tasks first, then render steps.
local function advance(seconds)
	local target = NOW + seconds
	while NOW < target - 1e-9 do
		NOW += STEP
		local due = {}
		for i = #queue, 1, -1 do
			if queue[i].at <= NOW + 1e-9 then
				table.insert(due, table.remove(queue, i))
			end
		end
		table.sort(due, function(a, b)
			return a.at < b.at
		end)
		for _, item in due do
			local ok, err = pcall(item.fn, table.unpack(item.args))
			if not ok then
				table.insert(LOG.errors, tostring(err))
			end
		end
		local names = {}
		for name in renderSteps do
			table.insert(names, name)
		end
		table.sort(names, function(a, b)   -- lower priority values run first, as in Roblox
			local pa, pb = renderSteps[a].priority, renderSteps[b].priority
			return if pa == pb then a < b else pa < pb
		end)
		for _, name in names do
			local fn = renderSteps[name] and renderSteps[name].fn
			if fn then
				local ok, err = pcall(fn, STEP)
				if not ok then
					table.insert(LOG.errors, tostring(err))
				end
			end
		end
	end
end

-- ------------------------------------------------------------------ instances
local PARENTS = {
	PointLight = "Light", SpotLight = "Light", SurfaceLight = "Light",
	Part = "BasePart", MeshPart = "BasePart", BasePart = "PVInstance", Model = "PVInstance",
}
local DEFAULTS = {
	ParticleEmitter = function(inst)
		inst.Rate = 20
		inst.Enabled = true
		inst.Lifetime = NumberRange.new(5, 10)
	end,
	PointLight = function(inst)
		inst.Brightness = 1
		inst.Enabled = true
	end,
	Trail = function(inst)
		inst.Lifetime = 2
	end,
	Camera = function(inst)
		inst.FieldOfView = 70
		inst.CameraType = Enum.CameraType.Custom
		inst.CFrame = CFrame.new(0, 10, 30)
	end,
	ColorCorrectionEffect = function(inst)
		inst.Brightness = 0
		inst.Contrast = 0
		inst.Saturation = 0
		inst.TintColor = Color3.new(1, 1, 1)
	end,
}

local methods = {}
local InstanceMT = {}
InstanceMT.__index = function(self, key)
	if key == "Parent" then
		return rawget(self, "_parent")
	end
	return methods[key]
end
InstanceMT.__newindex = function(self, key, value)
	if key ~= "Parent" then
		rawset(self, key, value)
		return
	end
	local old = rawget(self, "_parent")
	if old then
		local index = table.find(old._children, self)
		if index then
			table.remove(old._children, index)
		end
	end
	rawset(self, "_parent", value)
	if value then
		table.insert(value._children, self)
	end
end

local Instance = {}
function Instance.new(className)
	local inst = setmetatable({ ClassName = className, Name = className, _children = {}, _attrs = {}, __type = "Instance" }, InstanceMT)
	local init = DEFAULTS[className]
	if init then
		init(inst)
	end
	table.insert(LOG.created, inst)
	return inst
end

function methods.IsA(self, className)
	local current = self.ClassName
	while current do
		if current == className then
			return true
		end
		current = PARENTS[current]
	end
	return className == "Instance"
end
function methods.SetAttribute(self, name, value)
	self._attrs[name] = value
end
function methods.GetAttribute(self, name)
	return self._attrs[name]
end
function methods.GetChildren(self)
	return table.clone(self._children)
end
function methods.GetDescendants(self)
	local out = {}
	local function walk(inst)
		for _, child in inst._children do
			table.insert(out, child)
			walk(child)
		end
	end
	walk(self)
	return out
end
function methods.FindFirstChild(self, name, recursive)
	for _, child in (if recursive then methods.GetDescendants(self) else self._children) do
		if child.Name == name then
			return child
		end
	end
	return nil
end
function methods.Destroy(self)
	for _, child in table.clone(self._children) do
		child:Destroy()
	end
	self.Parent = nil
	rawset(self, "_destroyed", true)
end
function methods.Clone(self)
	local copy = setmetatable({}, InstanceMT)
	for key, value in pairs(self) do
		if key ~= "_parent" and key ~= "_children" and key ~= "_attrs" then
			rawset(copy, key, value)
		end
	end
	rawset(copy, "_children", {})
	rawset(copy, "_attrs", table.clone(self._attrs))
	for _, child in self._children do
		child:Clone().Parent = copy
	end
	return copy
end
function methods.PivotTo(self, cf)
	rawset(self, "_pivot", cf)
end
function methods.GetPivot(self)
	return rawget(self, "_pivot") or CFrame.new(0, 0, 0)
end
function methods.Emit(self, count)
	table.insert(LOG.emits, { name = self.Name, count = count, at = NOW })
end

-- ------------------------------------------------------------------ services
local workspace = Instance.new("Workspace")
local camera = Instance.new("Camera")
camera.Parent = workspace
workspace.CurrentCamera = camera

local services = {}
local IS_CLIENT = true
services.RunService = {
	IsClient = function()
		return IS_CLIENT
	end,
	BindToRenderStep = function(_, name, _priority, fn)
		renderSteps[name] = { fn = fn, priority = _priority or 0 }
	end,
	UnbindFromRenderStep = function(_, name)
		renderSteps[name] = nil
	end,
}
services.Debris = { AddItem = function(_, inst, seconds)
	task.delay(seconds, function()
		if not rawget(inst, "_destroyed") then
			inst:Destroy()
		end
	end)
end }
services.TweenService = { Create = function(_, inst, info, goals)
	local callbacks = {}
	return {
		Completed = { Once = function(_, fn)
			table.insert(callbacks, fn)
		end },
		Play = function()
			task.delay(info.Time, function()
				for key, value in goals do
					inst[key] = value
				end
				for _, fn in callbacks do
					fn()
				end
			end)
		end,
	}
end }
services.HttpService = { JSONEncode = function(_, value)
	return "report:" .. tostring(value.instances)
end }
services.ChangeHistoryService = { SetWaypoint = function() end }

local game = { GetService = function(_, name)
	local service = services[name]
	if not service then
		service = Instance.new(name)
		services[name] = service
	end
	return service
end }
local print = function() end
