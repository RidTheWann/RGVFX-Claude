-- RGVFX Play module. Lives at ReplicatedStorage.RGVFX.Play (installed by the build script).
--
--   local Play = require(game.ReplicatedStorage.RGVFX.Play)
--   local fx = Play.play(game.ReplicatedStorage.RGVFX.fire_slash, hitCFrame)
--
-- Play.play(template, cf, parent?, options?) clones an effect template built by
-- spec_to_luau.py, places it at `cf`, parents it to `parent` (default: workspace) and plays it:
--   * each ParticleEmitter fires after its `EmitDelay` attribute: `Emit(EmitCount)` when
--     EmitCount > 0, otherwise it is enabled for `ActiveTime` seconds (Rate-driven layers);
--   * Beams and Trails are enabled for `ActiveTime` seconds after `EmitDelay`;
--   * lights switch on after `EmitDelay` and tween their Brightness to 0 over `ActiveTime`;
--   * a camera shake plays on clients only, when the model's `CameraShake` attribute is
--     micro | light | medium | heavy (not `none`) and the camera is near the effect;
--   * screen effects (ScreenFx layers: impact_frame, flash, grade, fov_punch) play on
--     clients only, for cameras near the effect. `options.subjects` is a list of
--     characters or parts drawn as flat silhouettes during an impact frame;
--   * camera shots (CameraShot layers) play only when `options.cutscene` is true, on the
--     client: the camera is taken for the length of the shots and then handed back;
--   * timeline events (the template's `Events` folder) are reported through
--     `options.onEvent(name, kind, clone, note)` at their frame. The effect never deals
--     damage, plays an animation or a sound itself: do that in the callback, for example
--     apply damage on a `hit` event and play an animation track on an `anim` event.
--
--   Play.play(template, cf, nil, {
--       cutscene = true,
--       subjects = { casterCharacter, targetCharacter },
--       onEvent = function(name, kind, clone, note)
--           if kind == "hit" then applyDamage(clone:GetPivot()) end
--       end,
--   })
--
-- Full-screen flashes are uncomfortable for some players and unsafe for a few. Set
-- `Play.screenFxEnabled = false` (for example from a "reduce flashing" setting) to skip
-- every screen effect; the particles, lights and shake still play.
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
local Players = game:GetService("Players")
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
local SCREEN_FX_RANGE = 120 -- studs; cameras farther away than this get no screen effect

export type PlayOptions = {
	subjects: { Instance }?,
	target: Vector3?,
	cutscene: boolean?,
	onEvent: ((name: string, kind: string, clone: Instance, note: string) -> ())?,
}

Play.screenFxEnabled = true
local CLEANUP_PADDING = 0.1

local shakeSerial = 0

-- While a cutscene owns the camera, shakes are added by the cutscene loop instead.
local cutsceneActive = false
local cutsceneShakeAmplitude = 0
local cutsceneShakeStart = 0
local cutsceneShakeDuration = 0

local function numberAttribute(inst: Instance, name: string): number
	local value = inst:GetAttribute(name)
	return if type(value) == "number" then math.max(value, 0) else 0
end

-- True while the instance has not been destroyed or removed by the caller.
local function isLive(inst: Instance): boolean
	return inst.Parent ~= nil
end

-- One frame of shake: smooth noise on two axes plus a small roll, fading out as
-- (1 - t)^2. `elapsed` is in seconds, `t` is 0..1 over the shake.
local SHAKE_FREQUENCY = 18 -- noise cycles per second
local SHAKE_ROLL_DEGREES = 4 -- degrees of roll per stud of amplitude
local function shakeOffset(amplitude: number, elapsed: number, t: number, seed: number): CFrame
	local a = amplitude * (1 - t) * (1 - t)
	local n = elapsed * SHAKE_FREQUENCY
	local x = math.noise(seed, n) * 2
	local y = math.noise(seed + 17.3, n) * 2
	local roll = math.noise(seed + 41.7, n * 0.8) * 2
	return CFrame.new(x * a, y * a, 0) * CFrame.Angles(0, 0, math.rad(roll * a * SHAKE_ROLL_DEGREES))
end

local function shakeCamera(level: string, origin: Vector3)
	local config = SHAKE_LEVELS[level]
	if not config then
		return
	end
	local camera = workspace.CurrentCamera
	if cutsceneActive then
		cutsceneShakeAmplitude, cutsceneShakeDuration = config[1], config[2]
		cutsceneShakeStart = os.clock()
		return
	end
	-- A Scriptable camera is owned by the game (cutscene, custom rig): leave it alone.
	if not camera or camera.CameraType == Enum.CameraType.Scriptable then
		return
	end
	if (camera.CFrame.Position - origin).Magnitude > SHAKE_RANGE then
		return
	end

	shakeSerial += 1
	local bindName = "RGVFXShake" .. shakeSerial
	local undoName = bindName .. "Undo"
	local amplitude, duration = config[1], config[2]
	local started = os.clock()
	local seed = Random.new():NextNumber(0, 1000)
	-- The default camera scripts read the camera's CFrame back on the next frame, so an
	-- offset left in place accumulates into drift. Take the last offset out just before
	-- they run, and put a new one in just after.
	local applied: CFrame? = nil
	local function stop(current: Camera?)
		RunService:UnbindFromRenderStep(bindName)
		RunService:UnbindFromRenderStep(undoName)
		if applied and current then
			current.CFrame = current.CFrame * applied:Inverse()
		end
		applied = nil
	end
	RunService:BindToRenderStep(undoName, Enum.RenderPriority.Camera.Value - 1, function()
		local current = workspace.CurrentCamera
		if applied and current then
			current.CFrame = current.CFrame * applied:Inverse()
		end
		applied = nil
	end)
	RunService:BindToRenderStep(bindName, Enum.RenderPriority.Camera.Value + 1, function()
		local elapsed = os.clock() - started
		local t = elapsed / duration
		local current = workspace.CurrentCamera
		if t >= 1 or not current or current.CameraType == Enum.CameraType.Scriptable then
			stop(current)
			return
		end
		applied = shakeOffset(amplitude, elapsed, t, seed)
		current.CFrame = current.CFrame * applied
	end)
end

-- Mesh layers: pose A to pose B. The mesh appears after its delay at MeshScaleFrom of
-- its built size, eases to MeshScaleTo while spinning MeshSpin degrees about its own
-- up axis, and fades out over the last MeshFadeOut fraction of ActiveTime.
local MESH_STEP = 1 / 60
local MESH_EASES = {
	out_cubic = function(a: number): number
		return 1 - (1 - a) ^ 3
	end,
	out_quint = function(a: number): number
		return 1 - (1 - a) ^ 5
	end,
	linear = function(a: number): number
		return a
	end,
}
local function animateMesh(part: BasePart, delay: number, active: number)
	local size, baseCFrame = part.Size, part.CFrame
	local shown = part:GetAttribute("MeshTransparency")
	shown = if type(shown) == "number" then shown else 0
	local from = part:GetAttribute("MeshScaleFrom") or 1
	local to = part:GetAttribute("MeshScaleTo") or 1
	local spin = math.rad(part:GetAttribute("MeshSpin") or 0)
	local fade = math.clamp(part:GetAttribute("MeshFadeOut") or 0.5, 0, 1)
	local ease = MESH_EASES[part:GetAttribute("MeshEase")] or MESH_EASES.out_cubic
	local length = math.max(active, MESH_STEP)
	part.Transparency = 1
	local started
	local function step()
		if not isLive(part) then
			return
		end
		local a = math.clamp((os.clock() - started) / length, 0, 1)
		local k = ease(a)
		part.Size = size * (from + (to - from) * k)
		part.CFrame = baseCFrame * CFrame.Angles(0, spin * k, 0)
		local fadeStart = 1 - fade
		part.Transparency = if a <= fadeStart or fade <= 0 then shown
			else shown + (1 - shown) * ((a - fadeStart) / fade)
		if a < 1 then
			task.delay(MESH_STEP, step)
		else
			part.Transparency = 1
		end
	end
	task.delay(delay, function()
		if isLive(part) then
			baseCFrame = part.CFrame -- the clone may have been moved since it was built
			started = os.clock()
			step()
		end
	end)
end

local function numberOr(inst: Instance, name: string, default: number): number
	local value = inst:GetAttribute(name)
	return if type(value) == "number" then value else default
end

local function colorOr(inst: Instance, name: string, default: Color3): Color3
	local value = inst:GetAttribute(name)
	return if typeof(value) == "Color3" then value else default
end

-- Field-of-view punches are offsets added on top of a base value, so several can overlap
-- and a punch that outlives a cutscene still settles on the player's own field of view.
type Punch = { start: number, duration: number, delta: number }
local punches: { Punch } = {}
local fovBase = 70
local punchBound = false

local function fovOffset(): number
	local now = os.clock()
	local total = 0
	for i = #punches, 1, -1 do
		local punch = punches[i]
		local t = (now - punch.start) / punch.duration
		if t >= 1 then
			table.remove(punches, i)
		else
			total += punch.delta * (1 - t) * (1 - t)
		end
	end
	return total
end

-- Pushes the field of view by `delta` degrees and eases back over `duration`.
local function fovPunch(camera: Camera, delta: number, duration: number)
	if #punches == 0 and not cutsceneActive then
		fovBase = camera.FieldOfView
	end
	table.insert(punches, { start = os.clock(), duration = math.max(duration, 0.03), delta = delta })
	if punchBound then
		return
	end
	punchBound = true
	RunService:BindToRenderStep("RGVFXFovPunch", Enum.RenderPriority.Camera.Value + 2, function()
		local offset = fovOffset()
		local current = workspace.CurrentCamera
		-- During a cutscene the shot loop adds the offset itself.
		if current and not cutsceneActive then
			current.FieldOfView = math.clamp(fovBase + offset, 1, 120)
		end
		if #punches == 0 then
			RunService:UnbindFromRenderStep("RGVFXFovPunch")
			punchBound = false
		end
	end)
end

-- One or more frames where the world is a flat white (or black) and the subjects are the
-- opposite colour: the hand-drawn "impact frame" of action animation.
-- "ink" keeps the scene's shapes: greyscale pushed to pure black and white by a huge
-- Contrast (the community's impact-frame value); "ink_inverse" flips the polarity.
local INK_CONTRAST = 25000
local function impactFrame(camera: Camera, style: string, duration: number, subjects: { Instance }?)
	local white = style ~= "black" and style ~= "ink_inverse"
	local effect = Instance.new("ColorCorrectionEffect")
	effect.Name = "RGVFXImpactFrame"
	effect.Saturation = -1
	local inked = false
	if style == "ink" or style == "ink_inverse" then
		local contrast = if style == "ink" then INK_CONTRAST else -INK_CONTRAST
		-- Values this far outside the documented range are what artists ship; if the
		-- engine refuses or clamps them, fall back to the flat frame.
		inked = pcall(function()
			effect.Contrast = contrast
		end) and math.abs(effect.Contrast) > 2
	end
	if not inked then
		effect.Contrast = 1
		effect.Brightness = if white then 1 else -1
	end
	effect.Parent = camera
	Debris:AddItem(effect, duration)
	if subjects then
		for _, subject in subjects do
			if typeof(subject) == "Instance" and subject.Parent then
				local highlight = Instance.new("Highlight")
				highlight.Name = "RGVFXImpactFrame"
				highlight.FillColor = if white then Color3.new(0, 0, 0) else Color3.new(1, 1, 1)
				highlight.FillTransparency = 0
				highlight.OutlineTransparency = 1
				highlight.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
				highlight.Adornee = subject
				highlight.Parent = subject
				Debris:AddItem(highlight, duration)
			end
		end
	end
end

local function screenFlash(camera: Camera, color: Color3, intensity: number, duration: number)
	local effect = Instance.new("ColorCorrectionEffect")
	effect.Name = "RGVFXFlash"
	effect.TintColor = color
	effect.Brightness = math.clamp(intensity, 0, 1)
	effect.Parent = camera
	local info = TweenInfo.new(math.max(duration, 0.03), Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	TweenService:Create(effect, info, { Brightness = 0, TintColor = Color3.new(1, 1, 1) }):Play()
	Debris:AddItem(effect, duration + CLEANUP_PADDING)
end

-- Tints the whole picture for `duration` seconds, easing in and out.
local function screenGrade(camera: Camera, config: Instance, duration: number)
	local fadeIn = math.min(numberOr(config, "FadeIn", 0.1), duration / 2)
	local fadeOut = math.min(numberOr(config, "FadeOut", 0.25), duration / 2)
	local effect = Instance.new("ColorCorrectionEffect")
	effect.Name = "RGVFXGrade"
	effect.Parent = camera
	local target = {
		TintColor = colorOr(config, "Color", Color3.new(1, 1, 1)),
		Saturation = math.clamp(numberOr(config, "Saturation", 0), -1, 1),
		Contrast = math.clamp(numberOr(config, "Contrast", 0), -1, 1),
		Brightness = math.clamp(numberOr(config, "Brightness", 0), -1, 1),
	}
	local neutral = { TintColor = Color3.new(1, 1, 1), Saturation = 0, Contrast = 0, Brightness = 0 }
	TweenService:Create(effect, TweenInfo.new(math.max(fadeIn, 0.03)), target):Play()
	task.delay(duration - fadeOut, function()
		if isLive(effect) then
			TweenService:Create(effect, TweenInfo.new(math.max(fadeOut, 0.03)), neutral):Play()
		end
	end)
	Debris:AddItem(effect, duration + CLEANUP_PADDING)
end

-- A full-screen image drawn over the picture (speed lines, an impact burst). It lives in the
-- player's GUI, so post effects such as an impact frame do not wash it out. A sheet with a
-- grid plays as a flipbook at `Fps`; a single image just holds and fades.
local function screenOverlay(config: Instance, duration: number)
	local player = Players.LocalPlayer
	local playerGui = player and player:FindFirstChild("PlayerGui")
	local image = config:GetAttribute("Image")
	if not playerGui or type(image) ~= "string" then
		return
	end
	local screen = Instance.new("ScreenGui")
	screen.Name = "RGVFXOverlay"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 50
	local label = Instance.new("ImageLabel")
	label.Name = "Image"
	label.BackgroundTransparency = 1
	label.BorderSizePixel = 0
	label.Size = UDim2.fromScale(1, 1)
	label.ScaleType = Enum.ScaleType.Crop
	label.Image = image
	label.ImageColor3 = colorOr(config, "Color", Color3.new(1, 1, 1))
	local opacity = math.clamp(numberOr(config, "Transparency", 0), 0, 1)
	label.ImageTransparency = opacity
	label.Parent = screen

	local grid = math.max(1, math.floor(numberOr(config, "Grid", 1)))
	local frames = math.clamp(math.floor(numberOr(config, "Frames", 1)), 1, grid * grid)
	local cell = numberOr(config, "SheetPx", 0) / grid
	if grid > 1 and cell > 0 then
		label.ImageRectSize = Vector2.new(cell, cell)
		label.ImageRectOffset = Vector2.new(0, 0)
		local step = 1 / math.clamp(numberOr(config, "Fps", 15), 1, 30)
		local index = 0
		local function nextFrame()
			if not isLive(label) then
				return
			end
			index = (index + 1) % frames
			label.ImageRectOffset = Vector2.new((index % grid) * cell, math.floor(index / grid) * cell)
			task.delay(step, nextFrame)
		end
		task.delay(step, nextFrame)
	end
	screen.Parent = playerGui

	local fadeOut = math.min(numberOr(config, "FadeOut", 0), duration)
	if fadeOut > 0 then
		task.delay(duration - fadeOut, function()
			if isLive(label) then
				TweenService:Create(label, TweenInfo.new(fadeOut), { ImageTransparency = 1 }):Play()
			end
		end)
	end
	Debris:AddItem(screen, duration)
end

local function playScreenFx(config: Instance, origin: Vector3, options: PlayOptions?)
	local camera = workspace.CurrentCamera
	if not camera or (camera.CFrame.Position - origin).Magnitude > SCREEN_FX_RANGE then
		return
	end
	local kind = config:GetAttribute("Kind")
	local duration = numberAttribute(config, "ActiveTime")
	if kind == "impact_frame" then
		local style = config:GetAttribute("Style")
		impactFrame(camera, if type(style) == "string" then style else "white", duration,
			if options then options.subjects else nil)
	elseif kind == "flash" then
		screenFlash(camera, colorOr(config, "Color", Color3.new(1, 1, 1)), numberOr(config, "Intensity", 0.6), duration)
	elseif kind == "grade" then
		screenGrade(camera, config, duration)
	elseif kind == "fov_punch" then
		fovPunch(camera, numberOr(config, "FovDelta", 0), duration)
	elseif kind == "overlay" then
		screenOverlay(config, duration)
	end
end

local function vectorOr(inst: Instance, name: string, default: Vector3): Vector3
	local value = inst:GetAttribute(name)
	return if typeof(value) == "Vector3" then value else default
end

local function ease(alpha: number, style: string): number
	if style == "in" then
		return alpha * alpha
	elseif style == "out" then
		return 1 - (1 - alpha) * (1 - alpha)
	elseif style == "inout" then
		return alpha * alpha * (3 - 2 * alpha)
	end
	return alpha
end

type Shot = {
	start: number,
	length: number,
	from: Vector3,
	to: Vector3,
	lookFrom: Vector3,
	lookTo: Vector3,
	fovFrom: number?,
	fovTo: number?,
	ease: string,
}

-- Takes the camera for the span of the shots (positions are relative to `origin`), then
-- restores the camera exactly as it was. Only one cutscene runs at a time.
local function playShots(configs: { Instance }, origin: CFrame)
	local camera = workspace.CurrentCamera
	if cutsceneActive or not camera or #configs == 0 then
		return
	end
	local shots: { Shot } = {}
	for _, config in configs do
		local from = vectorOr(config, "From", Vector3.new(0, 6, 14))
		local look = vectorOr(config, "LookAt", Vector3.zero)
		local fov = config:GetAttribute("Fov")
		local fovTo = config:GetAttribute("FovTo")
		local style = config:GetAttribute("Ease")
		table.insert(shots, {
			start = numberAttribute(config, "EmitDelay"),
			length = math.max(numberAttribute(config, "ActiveTime"), 1 / 60),
			from = from,
			to = vectorOr(config, "To", from),
			lookFrom = look,
			lookTo = vectorOr(config, "LookAtTo", look),
			fovFrom = if type(fov) == "number" then fov else nil,
			fovTo = if type(fovTo) == "number" then fovTo else nil,
			ease = if type(style) == "string" then style else "linear",
		})
	end
	table.sort(shots, function(a, b)
		return a.start < b.start
	end)
	local first, last = shots[1], shots[#shots]
	local finish = last.start + last.length

	task.delay(first.start, function()
		local current = workspace.CurrentCamera
		if cutsceneActive or not current then
			return
		end
		cutsceneActive = true
		cutsceneShakeAmplitude = 0
		local savedType, savedSubject = current.CameraType, current.CameraSubject
		local savedCFrame = current.CFrame
		local savedFov = if #punches > 0 then fovBase else current.FieldOfView
		fovBase = savedFov
		current.CameraType = Enum.CameraType.Scriptable
		local started = os.clock() - first.start
		shakeSerial += 1
		local bindName = "RGVFXCutscene" .. shakeSerial

		local function finishCutscene()
			RunService:UnbindFromRenderStep(bindName)
			cutsceneActive = false
			local cam = workspace.CurrentCamera
			if cam then
				cam.CameraType = savedType
				cam.CameraSubject = savedSubject
				cam.FieldOfView = savedFov
				if savedType == Enum.CameraType.Scriptable then
					cam.CFrame = savedCFrame
				end
			end
		end

		RunService:BindToRenderStep(bindName, Enum.RenderPriority.Camera.Value + 1, function()
			local now = os.clock() - started
			local cam = workspace.CurrentCamera
			if now >= finish or not cam then
				finishCutscene()
				return
			end
			-- The active shot is the last one that has started; a new shot is a hard cut.
			local shot = first
			for _, candidate in shots do
				if candidate.start <= now then
					shot = candidate
				end
			end
			local alpha = ease(math.clamp((now - shot.start) / shot.length, 0, 1), shot.ease)
			local position = origin:PointToWorldSpace(shot.from:Lerp(shot.to, alpha))
			local target = origin:PointToWorldSpace(shot.lookFrom:Lerp(shot.lookTo, alpha))
			local frame = CFrame.lookAt(position, target)
			local shakeT = if cutsceneShakeDuration > 0 then (os.clock() - cutsceneShakeStart) / cutsceneShakeDuration else 1
			if cutsceneShakeAmplitude > 0 and shakeT < 1 then
				frame = frame * shakeOffset(cutsceneShakeAmplitude, os.clock() - cutsceneShakeStart, shakeT, 7.1)
			end
			cam.CFrame = frame
			local fov = savedFov
			if shot.fovFrom then
				fov = shot.fovFrom + ((shot.fovTo or shot.fovFrom) - shot.fovFrom) * alpha
			end
			cam.FieldOfView = math.clamp(fov + fovOffset(), 1, 120)
		end)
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

-- Stretches the effect from `origin` to `target`: its length (the X axis) is turned to point
-- at the target, and everything marked `At` = start / end (beam ends, source flares, end
-- splashes) moves to the two ends. Layers without the mark stay at the midpoint.
local function aim(clone: Instance, origin: Vector3, target: Vector3)
	local span = target - origin
	local length = span.Magnitude
	if length < 0.05 then
		return
	end
	local right = span.Unit
	local up = if math.abs(right.Y) > 0.99 then Vector3.new(1, 0, 0) else Vector3.new(0, 1, 0)
	local back = right:Cross(up).Unit
	place(clone, CFrame.fromMatrix(origin + span / 2, right, back:Cross(right), back))
	for _, inst in clone:GetDescendants() do
		if inst:IsA("Attachment") then
			local at = inst:GetAttribute("At")
			if at == "start" then
				inst.Position = Vector3.new(-length / 2, 0, 0)
			elseif at == "end" then
				inst.Position = Vector3.new(length / 2, 0, 0)
			end
		end
	end
end

function Play.play(template: Instance, cf: CFrame, parent: Instance?, options: PlayOptions?): Instance
	local clone = template:Clone()
	place(clone, cf)
	if options and typeof(options.target) == "Vector3" then
		aim(clone, cf.Position, options.target)
	end
	clone.Parent = parent or workspace

	local looping = clone:GetAttribute("Loop") == true
	local cleanupAfter = numberAttribute(clone, "TotalSeconds")

	if not looping then
		local shotConfigs: { Instance } = {}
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
			elseif inst:IsA("BasePart") and inst:GetAttribute("MeshScaleFrom") ~= nil then
				animateMesh(inst, delay, active)
				cleanupAfter = math.max(cleanupAfter, delay + active)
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
			elseif inst:IsA("Configuration") and inst:GetAttribute("ScreenFx") == true then
				if Play.screenFxEnabled and RunService:IsClient() then
					task.delay(delay, function()
						if isLive(inst) and Play.screenFxEnabled then
							-- pcall: post effects and FieldOfView need a live client camera.
							pcall(playScreenFx, inst, cf.Position, options)
						end
					end)
				end
				cleanupAfter = math.max(cleanupAfter, delay + active)
			elseif inst:IsA("Configuration") and inst:GetAttribute("CameraShot") == true then
				table.insert(shotConfigs, inst)
				cleanupAfter = math.max(cleanupAfter, delay + active)
			elseif inst:IsA("Configuration") and inst:GetAttribute("TimelineEvent") == true then
				local callback = if options then options.onEvent else nil
				if callback then
					local kind, note = inst:GetAttribute("Kind"), inst:GetAttribute("Note")
					task.delay(delay, function()
						if isLive(clone) then
							-- task.spawn: an error or a yield in game code must not stop the effect.
							task.spawn(callback, inst.Name, if type(kind) == "string" then kind else "custom",
								clone, if type(note) == "string" then note else "")
						end
					end)
				end
			end
		end
		if options and options.cutscene == true and RunService:IsClient() and #shotConfigs > 0 then
			pcall(playShots, shotConfigs, cf)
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
