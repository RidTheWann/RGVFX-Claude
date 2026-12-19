# Worked Examples: Input → Brief → Spec

Three complete runs of the pipeline. Each shows the user's input, the stage-by-stage decisions, the VFX Brief, and the `spec.json` (compact; every block passes `check_spec.py` with no errors). The briefs are shown in English here; at runtime the brief, including its headings, is written in the user's language, while the spec stays English.

## 1. Non-English input, all defaults

**Input:** `tebasan pedang api` (Indonesian: "fire sword slash")

| Stage | Decision |
|---|---|
| 0 Lock | `tebasan pedang api` ("fire sword slash") kept verbatim as one entry in `locked_terms`; `tebasan` also names the branch |
| 1 Classify | branch `slash` · role `payoff` · element `fire` · tier T3 (nothing stated) · one-shot |
| 2 Expand | 17 f template; T3 slash anatomy = 8 layers; fire gradient; micro shake |
| 3 Route | Arc and smoke from Blender flipbooks, hit-star from After Effects, the rest native |
| 4 Patch | Universal U01–U06, branch B01, Roblox R01–R05, BL01, AE01 |
| 5 Check | 0 errors, 0 warnings, buildable |

**VFX Brief** (delivered in Indonesian to this user)

- **Purpose:** A fiery sword slash that reads as the signature hit of a melee ability.
- **Summary:** slash · T3 · 0.57 s (17 f) · one-shot
- **Timeline:** anticipation f0–3 (glint on the blade) → impact f3–8 (arc sweeps, leading edge brightest; hit-star on the damage frame f4) → dissipation f8–17 (embers rise, thin smoke)

| Layer | Role | Blend | Source | Colour |
|---|---|---|---|---|
| arc_core (primary) | core | additive | Blender flipbook 4x4 | `#FFF7D6` → `#FFC23A` → `#FF6A13` |
| arc_body | body | additive | native | `#FFC23A` → `#B3200A` |
| tail | trail | additive | native | `#FFC23A` → `#B3200A` |
| hit_star | secondary | additive | After Effects 2x2 | white → `#FFC23A` |
| sparks | secondary | additive | native, stretched | `#FFF7D6` → `#FF6A13` |
| embers | secondary | additive | native | `#FFC23A` → `#B3200A` |
| smoke | smoke | alpha | Blender flipbook 4x4 | `#2B2220` |
| flash | light | – | PointLight, 4 f | `#FFC23A` |

- **Palette & shape:** hot cream core → orange → deep red, dark smoke backing; sharp crescent, tapering tail; turbulent upward embers.
- **Patches:** impact within the first 25% (U01); no white body (U02); fades without popping (U03); grayscale textures tinted in engine (U04); 2–3 f stagger (U05); varied particles (U06); arc follows the swing path and hitbox, ≤ 0.6 s (B01); additive = LightEmission 1 (R01); 1024² flipbooks, ≤ 30 fps (R02); stretched sparks (R03); dark backing (R04); mobile budget (R05); rendered on black (BL01); straight-alpha export (AE01).
- **What I assumed:** tier T3 (default) · arc reach 5 studs · stylized toon · third-person camera · 0.57 s total. Correct any of these and I will update the spec.

```json
{"rgvfx_spec":1,
"id":"fire_slash",
"purpose":"A fiery sword slash that reads as the signature hit of a melee ability.",
"branch":"slash",
"role":"payoff",
"element":"fire",
"style":"stylized_toon",
"tier":3,
"loop":false,
"locked_terms":["tebasan pedang api"],
"timing":{"fps":30,"total_f":17,"phases":[{"name":"anticipation","start_f":0,"end_f":3},{"name":"impact","start_f":3,"end_f":8},{"name":"dissipation","start_f":8,"end_f":17}]},
"palette":{"core":"#FFF7D6","mid":"#FF6A13","edge":"#B3200A","smoke":"#2B2220"},
"hitbox":{"shape":"arc","size_studs":[5,0.5,5]},
"camera":{"distance":"third_person","shake":"micro"},
"layers":[
{"id":"arc_core","role":"core","primary":true,"start_f":3,"dur_f":6,"blend":"additive","source":"blender_flipbook","texture":{"file":"slash_arc_4x4.png","grid":"4x4","frames":6,"size_px":1024,"bg":"black","mode":"OneShot","recipe":"slash_arc"},"roblox":{"class":"ParticleEmitter","emit_count":1,"props":{"Rate":0,"Lifetime":[0.2,0.2],"Speed":[0,0],"SpreadAngle":[0,0],"Size":[[0,4.2],[0.3,5.4],[1,5.8]],"Transparency":[[0,1],[0.08,0],[0.55,0.15],[1,1]],"Color":[[0,"#FFF7D6"],[0.4,"#FFC23A"],[1,"#FF6A13"]],"LightEmission":1,"LightInfluence":0,"Brightness":2,"ZOffset":0.5,"Orientation":"FacingCamera","Rotation":[0,0],"RotSpeed":[0,0],"FlipbookLayout":"Grid4x4","FlipbookMode":"OneShot","LockedToPart":true}}},
{"id":"arc_body","role":"body","primary":false,"start_f":3,"dur_f":8,"blend":"additive","source":"roblox_native","texture":{"file":"soft_streak_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"black","mode":"OneShot"},"roblox":{"class":"ParticleEmitter","emit_count":1,"props":{"Rate":0,"Lifetime":[0.26,0.26],"Speed":[0,0],"SpreadAngle":[0,0],"Size":[[0,5],[0.35,6.4],[1,7]],"Transparency":[[0,1],[0.1,0.35],[0.5,0.6],[1,1]],"Color":[[0,"#FFC23A"],[0.5,"#FF6A13"],[1,"#B3200A"]],"LightEmission":1,"LightInfluence":0,"Brightness":1,"ZOffset":0.2,"Orientation":"FacingCamera","LockedToPart":true}}},
{"id":"tail","role":"trail","primary":false,"start_f":4,"dur_f":8,"blend":"additive","source":"roblox_native","texture":{"file":"tail_fade_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"black","mode":"OneShot"},"roblox":{"class":"Trail","props":{"Lifetime":0.18,"MinLength":0.1,"FaceCamera":true,"TextureMode":"Stretch","WidthScale":[[0,1],[1,0]],"Transparency":[[0,0.2],[1,1]],"Color":[[0,"#FFC23A"],[1,"#B3200A"]],"LightEmission":1,"LightInfluence":0}}},
{"id":"hit_star","role":"secondary","primary":false,"start_f":4,"dur_f":3,"blend":"additive","source":"ae_flipbook","texture":{"file":"hitspark_2x2.png","grid":"2x2","frames":3,"size_px":1024,"bg":"black","mode":"OneShot","recipe":"hitspark"},"roblox":{"class":"ParticleEmitter","emit_count":1,"props":{"Rate":0,"Lifetime":[0.1,0.1],"Speed":[0,0],"Size":[[0,1.2],[0.2,3.4],[1,2.4]],"Transparency":[[0,0],[0.5,0.2],[1,1]],"Color":[[0,"#FFFFFF"],[0.5,"#FFF7D6"],[1,"#FFC23A"]],"LightEmission":1,"LightInfluence":0,"Brightness":3,"ZOffset":0.8,"Rotation":[-25,25],"FlipbookLayout":"Grid2x2","FlipbookMode":"OneShot"}}},
{"id":"sparks","role":"secondary","primary":false,"start_f":4,"dur_f":8,"blend":"additive","source":"roblox_native","texture":{"file":"spark_dot_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"black","mode":"OneShot"},"roblox":{"class":"ParticleEmitter","emit_count":12,"props":{"Rate":0,"Lifetime":[0.15,0.26],"Speed":[14,26],"SpreadAngle":[25,25],"Size":[[0,0.35],[1,0.05]],"Squash":[[0,1],[1,0.5]],"Transparency":[[0,0],[0.7,0.2],[1,1]],"Color":[[0,"#FFF7D6"],[0.35,"#FFC23A"],[1,"#FF6A13"]],"LightEmission":1,"LightInfluence":0,"Orientation":"VelocityParallel","Drag":0.2,"Acceleration":[0,-30,0],"Rotation":[0,0]}}},
{"id":"embers","role":"secondary","primary":false,"start_f":6,"dur_f":11,"blend":"additive","source":"roblox_native","texture":{"file":"spark_dot_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"black","mode":"OneShot"},"roblox":{"class":"ParticleEmitter","emit_count":8,"props":{"Rate":0,"Lifetime":[0.25,0.36],"Speed":[2,5],"SpreadAngle":[60,60],"Size":[[0,0.2],[1,0.05]],"Transparency":[[0,0],[0.6,0.3],[1,1]],"Color":[[0,"#FFC23A"],[1,"#B3200A"]],"LightEmission":1,"LightInfluence":0,"Acceleration":[0,7,0],"Drag":0.5,"RotSpeed":[-90,90]}}},
{"id":"smoke","role":"smoke","primary":false,"start_f":8,"dur_f":9,"blend":"alpha","source":"blender_flipbook","texture":{"file":"smoke_puff_4x4.png","grid":"4x4","frames":6,"size_px":1024,"bg":"rgba","mode":"OneShot","recipe":"erosion_puff"},"roblox":{"class":"ParticleEmitter","emit_count":5,"props":{"Rate":0,"Lifetime":[0.22,0.3],"Speed":[1,3],"SpreadAngle":[40,40],"Size":[[0,1.2],[1,2.6]],"Transparency":[[0,1],[0.15,0.6],[1,1]],"Color":[[0,"#2B2220"],[1,"#2B2220"]],"LightEmission":0,"LightInfluence":0.5,"ZOffset":-0.5,"Acceleration":[0,3,0],"Rotation":[0,360],"RotSpeed":[-30,30],"FlipbookLayout":"Grid4x4","FlipbookMode":"OneShot"}}},
{"id":"flash","role":"light","primary":false,"start_f":4,"dur_f":4,"blend":"additive","source":"roblox_native","texture":null,"roblox":{"class":"PointLight","props":{"Brightness":3,"Range":14,"Color":"#FFC23A","Shadows":false}}}],
"budget":{"devices":["desktop","mobile"],"max_emitters":8,"max_alive":150},
"patches":["U01","U02","U03","U04","U05","U06","B01","R01","R02","R03","R04","R05","BL01","AE01"],
"assumptions":[{"field":"tier","value":3,"reason":"default tier for a signature ability"},{"field":"hitbox.size_studs","value":[5,0.5,5],"reason":"typical one-handed sword reach in studs"},{"field":"style","value":"stylized_toon","reason":"most common Roblox look"},{"field":"camera.distance","value":"third_person","reason":"default Roblox camera"},{"field":"timing.total_f","value":17,"reason":"0.57 s, inside the 0.3-0.6 s slash range"}],
"acceptance":["The leading edge of the arc is the brightest element at f5","Hit-spark star appears on the damage frame (f4)","The whole effect ends by 0.6 s and fades out without popping","No pure white on the body layer; peak value is reserved for the core","Reads on both bright and dark maps"]}
```

## 2. A user-stated value outside the branch range

**Input:** `ice slash that lasts 2 seconds`

A slash normally lasts 0.3–0.6 s. The user said 2 seconds, so `total_f` is 60 and stays 60. Design around the number instead of arguing with it: the hit stays fast (impact f4–12, inside the first 25%), and the extra time becomes a frozen arc after-image, falling shards and mist, which suits ice ("snaps in, falls out slowly").

| Stage | Decision |
|---|---|
| 0 Lock | `ice slash`, `2 seconds` |
| 1 Classify | `slash` · `payoff` · `ice` · T3 (default) · one-shot |
| 2 Expand | 60 f; slash template stretched: anticipation 0–4, impact 4–12, dissipation 12–60; 7 layers |
| 4 Patch | B01 applies except its "≤ 0.6 s" clause, which the user's value overrides; R15 because the 10-frame arc needs a 0.4 s life |
| 5 Check | 0 errors; **warning T01** (2.00 s outside 0.3–0.6 s) → reported, not "fixed" |

**VFX Brief**

- **Purpose:** An ice sword slash whose frozen arc hangs in the air for two seconds before it crumbles.
- **Summary:** slash · T3 · 2.0 s (60 f) · one-shot
- **Timeline:** anticipation f0–4 (cold glint) → impact f4–12 (arc snaps in, hit-star f5) → dissipation f12–60 (frozen arc lingers and thins, shards fall, mist drifts, glints twinkle)
- **Layers:** arc_core (primary, additive, Blender 4x4) · frozen_arc (alpha after-image, 1.6 s) · hit_star (After Effects 2x2) · shards (alpha, gravity) · frost_mist (alpha, Blender 4x4) · glints (additive) · flash (PointLight)
- **Palette & shape:** white core → `#BFF3FF` → `#5CC8F2` → `#2E6FA8`, no smoke; angular shards, crisp crescent; sharp in, slow out.
- **Patches:** U01, U02, U03, U04, U05, U06, U10, B01 (duration clause overridden by your 2 s), R01, R02, R05, R15, BL01, BL02, AE01.
- **What I assumed:** tier T3 (default) · reach 5 studs · stylized toon · third-person camera · the 2 s is spent on the lingering frozen arc, the hit itself stays fast. **Note:** 2 s is longer than a typical slash (0.3–0.6 s); I kept your value. In a fast fight it may cover the next attack; say so if you want a shorter variant.

```json
{"rgvfx_spec":1,
"id":"ice_slash",
"purpose":"An ice sword slash whose frozen arc hangs in the air for two seconds before it crumbles.",
"branch":"slash",
"role":"payoff",
"element":"ice",
"style":"stylized_toon",
"tier":3,
"loop":false,
"locked_terms":["ice slash","2 seconds"],
"timing":{"fps":30,"total_f":60,"phases":[{"name":"anticipation","start_f":0,"end_f":4},{"name":"impact","start_f":4,"end_f":12},{"name":"dissipation","start_f":12,"end_f":60}]},
"palette":{"core":"#FFFFFF","mid":"#5CC8F2","edge":"#2E6FA8","smoke":null},
"hitbox":{"shape":"arc","size_studs":[5,0.5,5]},
"camera":{"distance":"third_person","shake":"micro"},
"layers":[
{"id":"arc_core","role":"core","primary":true,"start_f":4,"dur_f":12,"blend":"additive","source":"blender_flipbook","texture":{"file":"slash_arc_4x4.png","grid":"4x4","frames":10,"size_px":1024,"bg":"black","mode":"OneShot","recipe":"slash_arc"},"roblox":{"class":"ParticleEmitter","emit_count":1,"props":{"Rate":0,"Lifetime":[0.4,0.4],"Speed":[0,0],"SpreadAngle":[0,0],"Size":[[0,4.2],[0.2,5.6],[1,5.8]],"Transparency":[[0,1],[0.05,0],[0.5,0.15],[1,1]],"Color":[[0,"#FFFFFF"],[0.4,"#BFF3FF"],[1,"#5CC8F2"]],"LightEmission":1,"LightInfluence":0,"Brightness":2,"ZOffset":0.5,"Orientation":"FacingCamera","Rotation":[0,0],"RotSpeed":[0,0],"FlipbookLayout":"Grid4x4","FlipbookMode":"OneShot","LockedToPart":true}}},
{"id":"frozen_arc","role":"body","primary":false,"start_f":6,"dur_f":48,"blend":"alpha","source":"roblox_native","texture":{"file":"soft_streak_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"rgba","mode":"OneShot"},"roblox":{"class":"ParticleEmitter","emit_count":1,"props":{"Rate":0,"Lifetime":[1.6,1.6],"Speed":[0,0],"SpreadAngle":[0,0],"Size":[[0,5.2],[0.1,6],[1,6.2]],"Transparency":[[0,1],[0.05,0.35],[0.6,0.55],[1,1]],"Color":[[0,"#BFF3FF"],[0.4,"#5CC8F2"],[1,"#2E6FA8"]],"LightEmission":0,"LightInfluence":0,"ZOffset":0.2,"Orientation":"FacingCamera","Rotation":[0,0],"LockedToPart":false}}},
{"id":"hit_star","role":"secondary","primary":false,"start_f":5,"dur_f":3,"blend":"additive","source":"ae_flipbook","texture":{"file":"hitspark_2x2.png","grid":"2x2","frames":3,"size_px":1024,"bg":"black","mode":"OneShot","recipe":"hitspark"},"roblox":{"class":"ParticleEmitter","emit_count":1,"props":{"Rate":0,"Lifetime":[0.1,0.1],"Speed":[0,0],"Size":[[0,1.2],[0.2,3.4],[1,2.4]],"Transparency":[[0,0],[0.5,0.2],[1,1]],"Color":[[0,"#FFFFFF"],[1,"#BFF3FF"]],"LightEmission":1,"LightInfluence":0,"Brightness":3,"ZOffset":0.8,"Rotation":[-25,25],"FlipbookLayout":"Grid2x2","FlipbookMode":"OneShot"}}},
{"id":"shards","role":"secondary","primary":false,"start_f":6,"dur_f":30,"blend":"alpha","source":"roblox_native","texture":{"file":"shard_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"rgba","mode":"OneShot"},"roblox":{"class":"ParticleEmitter","emit_count":14,"props":{"Rate":0,"Lifetime":[0.5,0.9],"Speed":[8,16],"SpreadAngle":[30,30],"Size":[[0,0.4],[0.6,0.3],[1,0.1]],"Transparency":[[0,0],[0.7,0.2],[1,1]],"Color":[[0,"#EAFAFF"],[0.4,"#BFF3FF"],[1,"#2E6FA8"]],"LightEmission":0,"LightInfluence":0,"Drag":0.3,"Acceleration":[0,-30,0],"Rotation":[0,360],"RotSpeed":[-200,200]}}},
{"id":"frost_mist","role":"smoke","primary":false,"start_f":10,"dur_f":50,"blend":"alpha","source":"blender_flipbook","texture":{"file":"mist_puff_4x4.png","grid":"4x4","frames":16,"size_px":1024,"bg":"rgba","mode":"OneShot","recipe":"erosion_puff"},"roblox":{"class":"ParticleEmitter","emit_count":5,"props":{"Rate":0,"Lifetime":[1.2,1.6],"Speed":[0.5,1.5],"SpreadAngle":[40,40],"Size":[[0,1.4],[1,3]],"Transparency":[[0,1],[0.15,0.65],[1,1]],"Color":[[0,"#BFF3FF"],[1,"#5CC8F2"]],"LightEmission":0,"LightInfluence":0.5,"ZOffset":-0.5,"Acceleration":[0,-1,0],"Rotation":[0,360],"RotSpeed":[-20,20],"FlipbookLayout":"Grid4x4","FlipbookMode":"OneShot"}}},
{"id":"glints","role":"secondary","primary":false,"start_f":12,"dur_f":44,"blend":"additive","source":"roblox_native","texture":{"file":"spark_dot_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"black","mode":"OneShot"},"roblox":{"class":"ParticleEmitter","emit_count":10,"props":{"Rate":0,"Lifetime":[0.7,1.4],"Speed":[0.5,2],"SpreadAngle":[70,70],"Size":[[0,0],[0.2,0.22],[1,0.04]],"Transparency":[[0,0],[0.6,0.3],[1,1]],"Color":[[0,"#EAFAFF"],[1,"#5CC8F2"]],"LightEmission":1,"LightInfluence":0,"Drag":0.6,"Acceleration":[0,-3,0],"RotSpeed":[-60,60]}}},
{"id":"flash","role":"light","primary":false,"start_f":5,"dur_f":4,"blend":"additive","source":"roblox_native","texture":null,"roblox":{"class":"PointLight","props":{"Brightness":2.5,"Range":14,"Color":"#BFF3FF","Shadows":false}}}],
"budget":{"devices":["desktop","mobile"],"max_emitters":8,"max_alive":150},
"patches":["U01","U02","U03","U04","U05","U06","U10","B01","R01","R02","R05","R15","BL01","BL02","AE01"],
"assumptions":[{"field":"tier","value":3,"reason":"no tier word in the request; default"},{"field":"timing.phases","value":"impact f4-12, dissipation f12-60","reason":"the 2 s the user asked for is spent on a lingering frozen arc, falling shards and mist; the hit itself stays fast"},{"field":"hitbox.size_studs","value":[5,0.5,5],"reason":"typical one-handed sword reach"},{"field":"style","value":"stylized_toon","reason":"most common Roblox look; no style profile found"},{"field":"camera.distance","value":"third_person","reason":"default Roblox camera"}],
"acceptance":["The effect lasts 2.0 s (60 f), as requested","The arc is fully visible by f6 and its leading edge is the brightest element","The frozen arc after-image is dimmer than the core and has no pure white","Shards fall with gravity; mist and glints fade out with no popping","Reads on both bright and dark maps"]}
```

## 3. A tier word that beats the branch

**Input:** `small grenade explosion, basic`

"Small" and "basic" set the tier to T1, so the design gets three layers and no shockwave, decal, light or shake, even though an explosion can carry far more. No element is named; a grenade is a fire-and-smoke blast, recorded as an assumption.

| Stage | Decision |
|---|---|
| 0 Lock | `small`, `grenade explosion`, `basic` |
| 1 Classify | `explosion` · `payoff` · `fire` (assumed) · T1 · one-shot |
| 2 Expand | 30 f (short end of the range); impact f0–5 with no anticipation; flash + fireball (primary) + smoke |
| 3 Route | One Blender flipbook for the primary; flash and smoke are native sprites |
| 4 Patch | B06 as far as T1 allows: short flash, spiky fireball, smoke darkest and longest |
| 5 Check | 0 errors, 0 warnings; `buildable: true` |

**VFX Brief**

- **Purpose:** A small grenade blast that shows where the damage radius is and clears within a second.
- **Summary:** explosion · T1 · 1.0 s (30 f) · one-shot
- **Timeline:** impact f0–5 (3 f flash, fireball bursts to full size) → dissipation f5–30 (fireball erodes, dark smoke rises and thins)
- **Layers:** flash (core, additive, native) · fireball (primary body, additive, Blender 4x4) · smoke (alpha, native)
- **Palette & shape:** `#FFF7D6` → `#FFC23A` → `#FF6A13` → `#B3200A`, smoke `#2B2220`; spiky, not a perfect ball; fast out, slow fade.
- **Patches:** U01, U02, U03, U04, U05, U06, B06, R01, R02, R04, R10, BL01.
- **What I assumed:** fire element · 1.0 s total · 6-stud radius (set it to your real damage radius) · no camera shake at T1 · stylized toon.

```json
{"rgvfx_spec":1,
"id":"grenade_explosion",
"purpose":"A small grenade blast that shows where the damage radius is and clears within a second.",
"branch":"explosion",
"role":"payoff",
"element":"fire",
"style":"stylized_toon",
"tier":1,
"loop":false,
"locked_terms":["small","grenade explosion","basic"],
"timing":{"fps":30,"total_f":30,"phases":[{"name":"impact","start_f":0,"end_f":5},{"name":"dissipation","start_f":5,"end_f":30}]},
"palette":{"core":"#FFF7D6","mid":"#FF6A13","edge":"#B3200A","smoke":"#2B2220"},
"hitbox":{"shape":"sphere","size_studs":6},
"camera":{"distance":"third_person","shake":"none"},
"layers":[
{"id":"flash","role":"core","primary":false,"start_f":0,"dur_f":3,"blend":"additive","source":"roblox_native","texture":{"file":"glow_soft_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"black","mode":"OneShot"},"roblox":{"class":"ParticleEmitter","emit_count":1,"props":{"Rate":0,"Lifetime":[0.1,0.1],"Speed":[0,0],"Size":[[0,3],[0.3,9],[1,8]],"Transparency":[[0,0],[0.5,0.3],[1,1]],"Color":[[0,"#FFF7D6"],[1,"#FFC23A"]],"LightEmission":1,"LightInfluence":0,"Brightness":3,"ZOffset":0.5}}},
{"id":"fireball","role":"body","primary":true,"start_f":1,"dur_f":12,"blend":"additive","source":"blender_flipbook","texture":{"file":"fire_puff_4x4.png","grid":"4x4","frames":10,"size_px":1024,"bg":"black","mode":"OneShot","recipe":"erosion_puff"},"roblox":{"class":"ParticleEmitter","emit_count":5,"props":{"Rate":0,"Lifetime":[0.34,0.4],"Speed":[4,9],"SpreadAngle":[180,180],"Size":[[0,2.4],[0.3,5],[1,5.6]],"Transparency":[[0,1],[0.08,0.1],[0.5,0.3],[1,1]],"Color":[[0,"#FFC23A"],[0.4,"#FF6A13"],[1,"#B3200A"]],"LightEmission":1,"LightInfluence":0,"Brightness":1.5,"ZOffset":0.2,"Drag":0.2,"Rotation":[0,360],"RotSpeed":[-40,40],"FlipbookLayout":"Grid4x4","FlipbookMode":"OneShot"}}},
{"id":"smoke","role":"smoke","primary":false,"start_f":4,"dur_f":26,"blend":"alpha","source":"roblox_native","texture":{"file":"smoke_soft_1x1.png","grid":"1x1","frames":1,"size_px":512,"bg":"rgba","mode":"OneShot"},"roblox":{"class":"ParticleEmitter","emit_count":5,"props":{"Rate":0,"Lifetime":[0.6,0.85],"Speed":[2,5],"SpreadAngle":[180,180],"Size":[[0,2.5],[1,6]],"Transparency":[[0,1],[0.15,0.45],[1,1]],"Color":[[0,"#2B2220"],[1,"#2B2220"]],"LightEmission":0,"LightInfluence":0.5,"ZOffset":-0.5,"Drag":0.4,"Acceleration":[0,3,0],"Rotation":[0,360],"RotSpeed":[-30,30]}}}],
"budget":{"devices":["desktop","mobile"],"max_emitters":3,"max_alive":40},
"patches":["U01","U02","U03","U04","U05","U06","B06","R01","R02","R04","R10","BL01"],
"assumptions":[{"field":"element","value":"fire","reason":"a grenade blast is a fire-and-smoke explosion"},{"field":"timing.total_f","value":30,"reason":"1.0 s; short end of the 0.6-2.5 s explosion range because the request says small"},{"field":"hitbox.size_studs","value":6,"reason":"small blast radius in studs; set it to the real damage radius"},{"field":"camera.shake","value":"none","reason":"tier 1 has no screen response"},{"field":"style","value":"stylized_toon","reason":"most common Roblox look; no style profile found"}],
"acceptance":["The flash is over within 3 frames and the fireball peaks by f5","The fireball edge is spiky and reaches the 6-stud radius, not beyond","Smoke is the darkest and longest layer and is gone by 1.0 s","No pure white on the fireball","At most 11 particles alive at once"]}
```

## 4. A revision: `bikin lebih keren`

The spec of example 1 exists and was accepted. The words ask for better craft, not a bigger effect, so the tier, duration, hitbox and layer count stay.

| Step | Change (field: old → new) |
|---|---|
| Tighten the hit | `arc_core.Size` `[[0,4.2],[0.3,5.4],[1,5.8]]` → `[[0,3.2],[0.15,5.4],[1,5.8]]`, so the arc, hit-star and light all peak on f4 |
| Secondary motion | `sparks.Speed` `[14,26]` → `[16,32]`, `sparks.Squash` start 1 → 1.5; `embers.Size` gets a small swell |
| Grounding | all 8 layer slots are used, so `flash.Brightness` 3 → 4 instead of a new decal |
| Authored texture | `arc_body` reuses `slash_arc_4x4.png` instead of a generic streak; no new file |

Added: `{"field":"revision","value":"craft pass at T3","reason":"bikin lebih keren"}`. Not added: `"lebih keren"` in `locked_terms`. Untouched: `timing`, `palette`, `hitbox`, `camera.shake`. The reply is this table, the changed acceptance lines, the checker line and the build offer.

## Patterns to copy

| Situation | Do |
|---|---|
| Input in another language | Lock the user's words verbatim; classify from their meaning; brief in their language; spec in English |
| User gives a number | Use it exactly; redesign the phases around it; pass warnings on under "What I assumed" |
| User gives a tier word | It beats the default and the branch's usual richness |
| Nothing stated | Fill from the branch template and element table; one `assumptions` entry per default |
| A patch clause conflicts with the user | Apply the rest of the patch and say which clause the user's value overrides |
| Out-of-scope branch or tier | Full brief and spec, plus one scope sentence |
