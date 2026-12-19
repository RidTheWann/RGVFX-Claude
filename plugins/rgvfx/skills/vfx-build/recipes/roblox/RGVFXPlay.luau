-- RGVFX Play module. Lives at ReplicatedStorage.RGVFX.Play (installed by the build script).
--
--   local Play = require(game.ReplicatedStorage.RGVFX.Play)
--   local fx = Play.play(game.ReplicatedStorage.RGVFX.fire_slash, hitCFrame)
--
-- Play.play(template, cf, parent?) clones an effect template built by spec_to_luau.py,
-- places it at `cf`, parents it to `parent` (default: workspace) and plays it:
--   * each ParticleEmitter fires after its `EmitDelay` attribute: `Emit(EmitCount)` when
--     EmitCount > 0, otherwise it is enabled for `ActiveTime` seconds (Rate-driven layers);
--   * Beams and Trails are enabled for `ActiveTime` seconds after `EmitDelay`;
--   * lights switch on after `EmitDelay` and tween their Brightness to 0 over `ActiveTime`;
--   * a camera shake plays on clients only, when the model's `CameraShake` attribute is
--     micro | light | medium | heavy (not `none`) and the camera is near the effect.
--
-- One-shot effects clean themselves up: the clone is handed to Debris once every particle
-- that could still be alive has finished its Lifetime. It is never destroyed right after
-- Emit(), which would delete the particles on the same frame.
--
-- Looping effects (model attribute `Loop` = true; their emitters are already Enabled in
-- the template) keep running: play() returns the clone and schedules NO destruction.
-- The caller owns it: call Play.stop(clone) to let it fade out, or destroy it directly.
--
-- `Root` is anchored, so the effect stays where it is played. To follow a character,
-- unanchor the returned clone's parts and weld `Root` to the target, or move the clone
-- with clone:PivotTo(...) every frame. Trails only draw while the clone is moving.
--
-- Call play() on the client for the best result (no replication lag, camera shake works).
-- It also works on the server; the shake is skipped there.

local Debris = game:GetService("Debris")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Play = {}

-- Shake level -> { amplitude in studs, duration in seconds }.
local SHAKE_LEVELS = {
	micro = { 0.05, 0.12 },
	light = { 0.12, 0.18 },
	medium = { 0.25, 0.25 },
	heavy = { 0.45, 0.35 },
}
local SHAKE_RANGE = 80 -- studs; cameras farther away than this do not shake
local CLEANUP_PADDING = 0.1

local shakeSerial = 0

local function numberAttribute(inst: Instance, name: string): number
	local value = inst:GetAttribute(name)
	return if type(value) == "number" then math.max(value, 0) else 0
end

-- True while the instance has not been destroyed or removed by the caller.
local function isLive(inst: Instance): boolean
	return inst.Parent ~= nil
end

local function shakeCamera(level: string, origin: Vector3)
	local config = SHAKE_LEVELS[level]
	if not config then
		return
	end
	local camera = workspace.CurrentCamera
	-- A Scriptable camera is owned by the game (cutscene, custom rig): leave it alone.
	if not camera or camera.CameraType == Enum.CameraType.Scriptable then
		return
	end
	if (camera.CFrame.Position - origin).Magnitude > SHAKE_RANGE then
		return
	end

	shakeSerial += 1
	local bindName = "RGVFXShake" .. shakeSerial
	local amplitude, duration = config[1], config[2]
	local started = os.clock()
	local rng = Random.new()
	-- Runs right after the default camera update, which rewrites the CFrame every frame,
	-- so the offset never accumulates and nothing has to be restored afterwards.
	RunService:BindToRenderStep(bindName, Enum.RenderPriority.Camera.Value + 1, function()
		local t = (os.clock() - started) / duration
		local current = workspace.CurrentCamera
		if t >= 1 or not current or current.CameraType == Enum.CameraType.Scriptable then
			RunService:UnbindFromRenderStep(bindName)
			return
		end
		local a = amplitude * (1 - t)
		current.CFrame = current.CFrame * CFrame.new(rng:NextNumber(-a, a), rng:NextNumber(-a, a), 0)
	end)
end

local function place(clone: Instance, cf: CFrame)
	if clone:IsA("PVInstance") then
		-- For the generated Model this pivots around PrimaryPart `Root`.
		clone:PivotTo(cf)
		return
	end
	local root = clone:FindFirstChild("Root", true)
	if root and root:IsA("BasePart") then
		root.CFrame = cf
	end
end

function Play.play(template: Instance, cf: CFrame, parent: Instance?): Instance
	local clone = template:Clone()
	place(clone, cf)
	clone.Parent = parent or workspace

	local looping = clone:GetAttribute("Loop") == true
	local cleanupAfter = numberAttribute(clone, "TotalSeconds")

	if not looping then
		for _, inst in clone:GetDescendants() do
			local delay = numberAttribute(inst, "EmitDelay")
			local active = numberAttribute(inst, "ActiveTime")

			if inst:IsA("ParticleEmitter") then
				local count = math.floor(numberAttribute(inst, "EmitCount"))
				local maxLife = inst.Lifetime.Max
				if count > 0 then
					-- task.delay even for a zero delay: an emitter needs one frame in the
					-- world before Emit() reliably produces particles.
					task.delay(delay, function()
						if isLive(inst) then
							inst:Emit(count)
						end
					end)
					cleanupAfter = math.max(cleanupAfter, delay + maxLife)
				elseif inst.Rate > 0 then
					task.delay(delay, function()
						if isLive(inst) then
							inst.Enabled = true
						end
					end)
					task.delay(delay + active, function()
						if isLive(inst) then
							inst.Enabled = false
						end
					end)
					cleanupAfter = math.max(cleanupAfter, delay + active + maxLife)
				end
			elseif inst:IsA("Beam") or inst:IsA("Trail") then
				task.delay(delay, function()
					if isLive(inst) then
						inst.Enabled = true
					end
				end)
				task.delay(delay + active, function()
					if isLive(inst) then
						inst.Enabled = false
					end
				end)
				-- A Trail's segments outlive the moment it is disabled by its Lifetime.
				local tail = if inst:IsA("Trail") then inst.Lifetime else 0
				cleanupAfter = math.max(cleanupAfter, delay + active + tail)
			elseif inst:IsA("Light") then
				inst.Enabled = false
				task.delay(delay, function()
					if not isLive(inst) then
						return
					end
					inst.Enabled = true
					if active > 0 then
						local info = TweenInfo.new(active, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
						TweenService:Create(inst, info, { Brightness = 0 }):Play()
					else
						inst.Enabled = false
					end
				end)
				cleanupAfter = math.max(cleanupAfter, delay + active)
			end
		end
	end

	local shake = clone:GetAttribute("CameraShake")
	if RunService:IsClient() and type(shake) == "string" and shake ~= "none" then
		task.delay(numberAttribute(clone, "CameraShakeDelay"), function()
			if isLive(clone) then
				-- pcall: binding to the render step is refused outside a running client.
				pcall(shakeCamera, shake, cf.Position)
			end
		end)
	end

	if not looping then
		Debris:AddItem(clone, cleanupAfter + CLEANUP_PADDING)
	end
	return clone
end

-- Ends a looping effect gracefully: stops emission, lets live particles finish, fades the
-- lights, then removes the clone. Safe to call on a one-shot clone too.
function Play.stop(clone: Instance)
	local longest = 0
	for _, inst in clone:GetDescendants() do
		if inst:IsA("ParticleEmitter") then
			inst.Enabled = false
			longest = math.max(longest, inst.Lifetime.Max)
		elseif inst:IsA("Trail") then
			inst.Enabled = false
			longest = math.max(longest, inst.Lifetime)
		elseif inst:IsA("Beam") then
			inst.Enabled = false
		elseif inst:IsA("Light") then
			TweenService:Create(inst, TweenInfo.new(0.25), { Brightness = 0 }):Play()
			longest = math.max(longest, 0.25)
		end
	end
	Debris:AddItem(clone, longest + CLEANUP_PADDING)
end

return Play
