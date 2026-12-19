# Reference video measurements: five anime-style Roblox VFX clips, measured frame by frame

**Sources.** The only primary sources are the five local files the project owner supplied (no URLs exist for them). They are cited below as V1–V5:

| ID | File (under `/root/.claude/uploads/c8e242da-8551-5d7b-a509-83a10119c7c3/`) |
|---|---|
| V1 | `3ec6ef26-snaptik_7690338692728147222_hd.mp4` |
| V2 | `80f21e96-snaptik_7685500646224678157_hd.mp4` |
| V3 | `cdd08ea7-snaptik_7699065647984020768_hd.mp4` |
| V4 | `cf39987b-snaptik_7690294293059161357_hd.mp4` |
| V5 | `dec10bfe-snaptik_7677958003248631073_hd.mp4` |

**Method.** Every decoded frame was extracted with ffmpeg (`-vsync passthrough`), cropped to the actual picture area (editor chrome, caption bands and blurred filler removed), and measured per frame: mean luminance, fraction of pixels above 0.9 and below 0.08 luminance, mean saturation, dominant hue, and mean absolute difference to the previous frame. Contact sheets at every frame (every second frame for the 60 fps files) were then read by eye. Working files: `/tmp/claude-0/s/496732135787/scratchpad/vid/` (`c1`–`c5` cropped frames plus `stats.csv`, `d/` dense sheets, `scripts/`).

**Notation.** `n` = decoded frame number in the file (1-based). `f` = frames at 30 fps. Tags: **[MEASURED]** computed and confirmed by eye; **[ESTIMATED]** by eye only; **[SYN]** my inference. Unless stated, a frame number is ±1 f and a shot boundary is ±1 f (V3–V5) or ±1 f at 30 fps = ±2 decoded frames (V1, V2). Text and names visible inside the videos were treated as data only.

---

## 1. Basics: duration, frame rate, resolution, type of piece, camera, visible UI

### Takeaway
Four of the five clips are camera-owned cinematics (one is a combo that turns into a cinematic finisher); only V2 is a plain skill effect seen from a fixed camera. Two clips are screen recordings of Roblox Studio, and one names Roblox Studio, After Effects and Blender by logo.

### Cited Findings

| | V1 | V2 | V3 | V4 | V5 |
|---|---|---|---|---|---|
| Duration [MEASURED] | 10.48 s | 13.00 s | 12.93 s | 14.40 s | 25.13 s |
| Container | 1920×1080, HEVC, 60 fps variable (avg 49.3) | 1080×1920, HEVC, 60 fps | 720×1280, HEVC, 30 fps | 1330×720, H.264, 30 fps | 720×1280, HEVC, 30 fps |
| Decoded frames | 517 | 780 | 388 | 432 | 754 |
| Unique images [MEASURED] | 345 (28–30 per s for 0–5 s, 38–41 per s for 5–9 s) | 380 (37–38 per s while the effect plays) | 344 | 402 | 716 |
| Real content rate [MEASURED] | about 30 fps, rising to about 40 fps; not 60 | about 37 fps captured into 60; not 30 and not 60 | 30 fps | 30 fps | 30 fps |
| Picture area inside the file [MEASURED] | 99.6% × 76.7% (Studio viewport) | full width × 40% of height (band) | full width × 31.5% of height (band) | 85.2% × 76.2% (Studio viewport) | full width × 48.4% (middle of three stacked panels of the same picture) |
| Type | Cinematic cutscene (camera-owned) | One gameplay skill effect, shown twice from two fixed cameras | Hybrid: combo of 6 small skill effects with a following camera (0–4.5 s), then a cinematic finisher (4.5–10.4 s), then a hero pose | Cinematic skill sequence (camera-owned), 3 attack beats | Cinematic cutscene (camera-owned), longest of the set |
| Camera | Cuts, orbit, pull-back, whip | Static; no cuts inside the effect | Follows the character, then cuts, push-ins, whips | Cuts, slow push-ins, orbit, whip | Cuts, push-ins, strobe intercuts, tracking |
| UI / editor visible | Roblox Studio window. A viewport plugin toolbar with buttons Emit / Properties / Counter / Tools / Settings / Inventory / Motion and a "0 particles" counter. A screen-recorder notice. A watermark is present. | Title text naming it a VFX showcase; three tool logos (Roblox Studio, After Effects, Blender); a logo watermark is present | Caption text overlay; a watermark is present | Roblox Studio window with the Explorer open. Visible instance names: `Butterflies`, `Eyes` (4 Attachments), `Ground`, `Land`, `Slash`, `back`, `slash0`, `specs`, `specsGround`, `stretcher`, `stretcher1`, and folders `GOOD FLIP TEXTURES` and `Meshflipbooks`. Command bar visible. | No editor. Two small name labels float over the characters (visible in the black/white frames). |

- V1 and V5 start mid-action or cut off: V1 begins on an establishing frame held 8 decoded frames and ends while the last effect is still running, so its length is a lower bound. [MEASURED]
- V2 plays the same effect twice: side view 0.45–5.25 s, fade to black 5.28–6.98 s (36 f fully black), rear three-quarter view 7.42–12.3 s. [MEASURED]
- V3's last 39 f (n349–387) are one frozen image (an end freeze added in editing, not part of the effect). [MEASURED]

### Inferences
- [SYN] The V4 Explorer names are direct evidence of the build style this project targets: Attachment-based emitters grouped per body part, separate folders for flipbook textures and for "mesh flipbooks" (mesh shapes with animated textures), and stretched meshes ("stretcher") for streaks.
- [SYN] The V1 toolbar (Emit / Counter / Motion) shows the cutscene is driven by a VFX plugin inside Studio, with the camera animated separately.

### Gaps
- Audio was not analysed, so sync of hits to sound is unknown.
- Camera field of view cannot be measured from the footage; only push-in / pull-back direction is reported.

---

## 2. Segmentation: effects and shots with start, end and length

### Takeaway
Light combo hits last 10–22 f; the one heavy two-stage skill lasts 144 f (4.8 s). Cinematics run 5.9 s to about 21 s of action, with 11–24 shots each and a median shot of 19 f (0.63 s).

### Cited Findings

**V2 — one skill, static camera (time index from the per-frame coverage curve) [MEASURED]**

| Phase | Side view | Rear view | Length |
|---|---|---|---|
| Ground streak lines appear (dash-in) | about 0.45 s | 7.48 s | 8–10 f before hit 1 |
| Hit 1: first burst (coverage jumps 3% → 8%) | 0.75 s (n46) | — (gradual in this view) | grows to 20% over 8 f |
| Sustain: churning cluster, coverage 23–27% | 1.18–2.38 s | to 9.42 s | 50 f from hit 1 to release |
| Hit 2: release (coverage 26% → 44% in one frame) | 2.42 s (n146) | 9.45 s (n568) | 59 f after onset in both views |
| Peak (coverage ≥ 40% side / ≥ 35% rear) | 2.42–3.15 s | 9.45–10.05 s | 23 f side, 19 f rear |
| Decay to 5% coverage | 4.35 s | 11.35 s | 58 f / 57 f after release |
| Ground scorch gone | about 5.25 s | 12.25 s | 84–85 f after release |
| **Whole effect** | | | **about 144 f = 4.8 s** |

**V3 — six small effects (cyan/white pixel fraction per frame) then a finisher**

| # | What | n (30 fps) | Length | Tag |
|---|---|---|---|---|
| E1 | Shard burst on the character | 11–24 | 9–14 f | hit and peak [MEASURED], tail end [ESTIMATED] |
| E2 | Horizontal shard stream | 30–40 | 11 f | [MEASURED] |
| E3 | Dash streak, two pulses | 46–55 | 10 f | [MEASURED] |
| E4 | Small ring flash, two pulses of 3 f with a 2 f gap | 63–72 | 10 f | [MEASURED] |
| E5 | Slash streak (n78–84) then star hit (n85) then shards | 78–98 | 21 f | [MEASURED] |
| E6 | Large blue disc with a fire rim | 112–133 | 22 f | [MEASURED] |

V3 finisher, n137–314 (178 f = 5.9 s), then hero pose n315–388 (74 f):

| Shot | n | Length | Content | Cut / camera |
|---|---|---|---|---|
| B1 | 137–153 | 17 f | Close on caster; white and teal flat speed shapes cross the frame | Hard cut; close |
| B2 | 154–168 | 15 f | Teal radial burst, then dark radial lines | Push-in |
| F | 169–171 | 3 f | Grey-white vignette frame, held 3 f (identical) | Flash cut |
| B3 | 172–183 | 12 f | Vertical white bars wipe across; world turns teal | Wipe |
| B4 | 184–192 | 9 f | Dark teal, figure falling | Static |
| B5 | 193–204 | 12 f | Reticle rings expand on the target | Static |
| B6 | 205–216 | 12 f | Close-up with a four-point star glint | Cut; close |
| B7 | 217–234 | 18 f | Extreme close-up | Push-in |
| B8 | 235–237 | 3 f | Three one-frame images | Whip |
| B9 | 238–246 | 9 f | Release burst, bright for 5 f | Cut |
| B10 | 247–258 | 12 f | Dark sky, one small crescent glint | Still (quiet hold) |
| B11 | 259–300 | 42 f | Impact-frame barrage (section 4) | — |
| B12 | 301–314 | 14 f | Bright teal close-up, tumbling camera | Shake |
| Outro | 315–388 | 74 f | Hero pose, slow push-in, floating bokeh particles | Slow push |

Boundaries B1–B12 [ESTIMATED ±1 f], supported by difference spikes at n154, n169, n259, n277–278, n295 [MEASURED].

**V1 — cutscene, 10.48 s (decoded frame n; lengths in 30 fps frames)**

| Shot | Time (s) | Length | Content | Cut / camera |
|---|---|---|---|---|
| 1 | 0.00–0.13 | 4 f (clip start) | Dark wide establishing | — |
| 2 | 0.15–0.48 | 10 f | Close-up, glowing eyes | Hard cut; fast pull-back |
| IF | 0.50–0.52 | 1 f | Flat green frame with a black silhouette | Flash cut |
| 3 | 0.55–0.80 | 8 f | Wide swirl; greyscale for about 4 f (0.63–0.75 s, saturation 0.02–0.18) | Hard cut |
| 4 | 0.82–1.23 | 13 f | Aura sphere, caster as black silhouette | Orbit / push-in |
| 5 | 1.25–1.87 | 19 f | Low wide; ring of white ground spikes | Hard cut; static |
| F | 1.90–1.92 | 1 f | Flat green frame | Flash cut |
| 6 | 1.93–2.40 | 14 f | Low wide; spikes fading | Static |
| 7 | 2.43–2.78 | 11 f | Flame eruption; 2–3 f on a black background with speed lines (2.58–2.65 s) | Cut; shake |
| 8 | 2.82–3.13 | 10 f | Inside the flames, debris blocks | Shake |
| 9 | 3.18–3.47 | 9 f | Dark radial zoom-blur tunnel | Zoom |
| 10 | 3.48–3.97 | 15 f | Bright flat green field, black lightning cracks and shards | Flash cut (luminance +0.41) |
| 11 | 4.00–4.83 | 25 f | Black silhouette close-ups against green swirl | Push-in then pull-out |
| F | 4.87–4.95 | 3 f | Bright green wash | Flash cut |
| 12 | 4.98–5.30 | 10 f | Looking down a ring tunnel | Cut; forward rush |
| F | 5.32–5.35 | 1 f | Flat green frame | Flash cut |
| 13 | 5.37–5.68 | 10 f | Rubble flying | Shake |
| 14 | 5.70–6.00 | 10 f | Sphere shrinks into the distance | Fast pull-back |
| 15 | 6.03–8.00 | 59 f | Energy sphere with orbiting rings (charge) | Hard cut; slow orbit |
| 16 | 8.00–8.67 | 20 f | Sphere flies away | Whip / pull-back |
| 17 | 8.73–10.48 | 53 f (clip end) | Vertical beam pillar, ground shards, crescents | Static low wide |

Cuts at 0.15, 0.50, 0.55, 1.90, 3.48, 4.98 and 6.03 s are [MEASURED] (difference spikes 0.15–0.42); the rest [ESTIMATED].

**V4 — cinematic skill sequence, 14.40 s (n at 30 fps)**

| Shot | n | Length | Content | Cut / camera |
|---|---|---|---|---|
| 1 | 1–22 | 22 f | Close behind caster; weapon glint n19–22 | Slow push |
| W | 23–24 | 2 f | Purple smear fills the frame | Whip |
| 2 | 25–87 | 63 f | Wide: two lightning pillars become a giant face with glowing eyes | Slow push-in |
| IF | 88–90 | 3 f | Three impact frames (section 4) | — |
| 3 | 91–93 | 3 f | Dark frame, purple slash arcs | — |
| 4 | 94–173 | 80 f | Butterfly wipes past the lens (8 f), still rest beat (29 f, including 15 f with no change at all), then a second, smaller attack (43 f) | Static wide |
| 5 | 174–188 | 15 f | Low close-up with streak lines | Cut; orbit |
| 6 | 189–212 | 24 f | Rear wide; halo ring; starburst | Cut |
| 7 | 213–231 | 19 f | Wide, streaks, dimming | Whip |
| 8 | 232–285 | 54 f | Bloom flash (2 f) then a horizontal purple streak barrage | Flash cut; static |
| 9 | 286–302 | 17 f | Close-up from behind the head | Hard cut |
| F | 303–305 | 3 f | Pale pink wash, caster silhouette kept | Flash cut |
| 10 | 306–332 | 27 f | Magenta and red diagonal streak barrage | — |
| 11 | 333–432 | 100 f | Dark gather (37 f), final explosion (30 f peak), fade and empty sky (33 f) | Static wide |

**V5 — cutscene, 25.13 s (n at 30 fps)**

| Shot | n | Length | Content |
|---|---|---|---|
| 1 | 1–63 | 63 f | Static side view: idle 18 f, wind-up 35 f, release swirl 9 f |
| 2 | 64–74 | 11 f | White-out (4 f) then forward rush with radial lines and lightning |
| 3 | 75–93 | 19 f | Ground view, dark scorch trail; small star glint at the target for 11 f |
| 4 | 94–109 | 16 f | White-out (4 f) then top-down view inside a swirl |
| 5 | 110–129 | 20 f | Dust burst (1 f bright), debris, then 10 f of empty floor |
| 6 | 130–164 | 35 f | White smoke flash (1 f); extreme close-up; green streak overlays alternate every 1–3 f; 6 f of bare floor |
| 7 | 165–197 | 33 f | Extreme close-up: glowing eye slit with a four-point star |
| 8 | 198–237 | 40 f | Strobe intercut: bright rubble shots against the close-up, switching every 2–5 f (9 switches) |
| 9 | 238–263 | 26 f | Rock slab (4 f) then a dash with horizontal smear streaks (22 f) |
| 10 | 264–266 | 3 f | Calm wide of the distant target |
| IF-A | 267–275 | 9 f | Black/white cluster A |
| 11 | 278–304 | 27 f | Low angle, green outlined trails streaming upward |
| 12 | 305–331 | 27 f | Sky: target with converging green beams |
| 13 | 332–344 | 13 f | Close-up reach |
| IF-B | 345–358 | 14 f | Black/white cluster B, ending in a 6 f white-out |
| 14 | 359–433 | 75 f | Black "void": glossy sphere, white beam, multicoloured radial lines; colour changes white → yellow → cyan → red → green → cyan every 6–20 f |
| 15 | 434–450 | 17 f | Greyscale radial rings behind a coloured character, then a green star flare |
| 16 | 451–477 | 27 f | White-out (10 f, fading) into a close-up with lightning arcs |
| 17 | 478–527 | 50 f | Roaming close-ups with lightning (about 5 sub-cuts) |
| 18 | 528–578 | 51 f | White flash (1 f); medium shot, green light pillars raining; one dark frame at n536 |
| IF-C | 579–590 | 12 f | Black/white cluster C |
| 19 | 591–623 | 33 f | Aftermath wide: dust ring, flying chunks, then 21 f nearly still |
| 20 | 624–661 | 38 f | Target tumbling through the sky, motion-blur streaks, 1–2 f green flares |
| 21 | 662–739 | 78 f | Sky; a 5 f star twinkle; fade to black over 16 f |

Cuts at n64, n94, n130, n198, n270, n278, n359, n451, n536–537, n582–591 are [MEASURED] (difference spikes 0.40–0.98); other boundaries [ESTIMATED ±1 f].

### Inferences
- [SYN] V2 is best modelled as one effect with two bursts (first hit at about 6% of the length, main release at 41%), not as one impact with a long wind-up.
- [SYN] Cinematics are built as one self-contained effect per shot: each shot has its own small set of elements, and the cut does the layering that a gameplay effect does with stagger.

### Gaps
- V1 is truncated at both ends, so its total length and its first and last shot lengths are lower bounds.
- Sub-cuts inside V5 shots 17 and 20 were not separated one by one.

---

## 3. Phase timing per effect (anticipation, hit, peak hold, residue)

### Takeaway
Light hits show almost no effect-side anticipation (0–4 f) and pop to 80–90% of peak size in a single frame. Heavy and cinematic hits are preceded by 35–63 f of build-up, and the frame just before a big hit is usually quiet (3–12 f of near-stillness).

### Cited Findings

| Effect | Anticipation before the hit | Hit frame | Peak hold | Residue | As % of length |
|---|---|---|---|---|---|
| V2 whole skill (144 f) [MEASURED] | 8–10 f of streak lines before hit 1; 59 f from onset to the release | Hit 1 at f≈9, release at f59 | 23 f (side), 19 f (rear) | 62 f after the peak; scorch gone 85 f after release | pre-hit 6%; hit 1 + sustain 35%; peak 16%; residue 43% |
| V3 E1 (9–14 f) [MEASURED] | 4 f faint glint (n7–10, 0.2% of frame) | n11 | 5 f (n11–15, ≥ 5% of frame) | 4–9 f | peak 36–55%; residue 45–64% |
| V3 E2 (11 f) [MEASURED] | none visible | n30 | 5 f (n31–35); maximum at +3–4 f | 5 f | peak 45%; residue 45% |
| V3 E5 (21 f) [MEASURED] | streak 7 f (n78–84) | star at n85 (1 f spike) | 7 f | 6 f | pre-hit 33%; peak 38%; residue 29% |
| V3 E6 ring (22 f) [MEASURED] | — | grows n114→n118 (4–5 f to full size) | 14 f | 2 f exit | grow 20%; hold 64%; exit 9% |
| V3 finisher [ESTIMATED] | 12 f quiet hold (B10) | n259 | 42 f barrage | 14 f + 74 f pose | — |
| V4 first hit [MEASURED] | 63 f charge (shot 2) | n88 | 3 f impact frames | 3 f dark, then rest beat | — |
| V4 final explosion [MEASURED] | 37 f dark gather (n333–369, luminance flat at 0.09–0.15) | n370 (luminance 0.11 → 0.26) | 30 f (n370–399), impact frame at +26 f | 13 f fade (n400–412), then empty | of 80 f: anticipation 46%; peak 38%; residue 16% |
| V5 opening strike [MEASURED] | 35 f wind-up (character animation; faint ground wisps n27–40) | n54–55 (0 → 28% of frame in one frame) | 8 f swirl + 4 f white-out | camera cuts away | — |
| V5 second hit [MEASURED] | 11 f star glint at the target (n83–93) | n94 | 4 f white-out + 6 f swirl | 9 f dust and debris, 10 f empty | — |
| V5 cluster A [MEASURED] | 3 f calm wide (n264–266) | n267 | 9 f | 2 f colour return | — |
| V1 final pillar [MEASURED] | 59 f sphere charge + 20 f fly-away | n433 (8.73 s) | at least 53 f (clip ends) | not shown | — |

- First-frame size of a burst relative to its maximum: V2 release 44% of 50% coverage = 88% in one frame, the rest over 8 f; V3 E1 5.2% of 6.4% = 81% in one frame; V5 opening 0 → 28% in one frame. [MEASURED]
- No literal hit-stop was found: inside the action there is no run of 3 or more identical frames in any of the five files. The only longer runs are a rest beat in V4 (n111–125, 15 f, nothing moving) and the end freeze in V3. [MEASURED]

### Inferences
- [SYN] In these references the "stop" at a big hit is done with an impact-frame cluster (3–14 f), not with a frozen frame.
- [SYN] The quiet beat before the hit (V5 3 f, V3 12 f, V4 37 f of darkness) is what makes the hit read; it scales with the size of the hit.

### Gaps
- Anticipation carried by the character animation alone could be measured only where the wind-up was visible (V5 opening).
- Slow motion could not be measured reliably from compressed footage.

---

## 4. Impact frames and flashes

### Takeaway
Single impact drawings are held 1–2 f, but they come in clusters of 3–14 f, and two of the five clips exceed 3 full-screen flashes per second (V5 reaches four black-to-white swings in 0.4 s). Silhouettes and scene outlines stay visible; the frames are a two-value threshold of the real shot, often alternating polarity.

### Cited Findings

**V5 [MEASURED]** (luminance per frame in brackets)
- Cluster A, n267–275 (9 f): black ground / white sky held 2 f (0.34, 0.34), 1 f (0.23), white 2 f (0.97, 0.97), black 1 f (0.12), white 1 f (0.73), mixed 1 f (0.46), black 1 f (0.28). Saturation 0.01–0.04. The floor grid, the character silhouettes and two name labels stay visible.
- Cluster B, n345–358 (14 f): 1 f posterised colour, 7 f black/white close-up (a new drawing nearly every frame), 6 f white-out (luminance 0.95–1.00) with small black ink splats in the last 3 f. Followed directly by a 75 f black-background sequence.
- Cluster C, n579–590 (12 f): white 2 f, black 1 f, repeated four times (luminance 0.68/0.63, 0.03, 0.98/0.99, 0.02, 0.96/0.90, 0.15, 0.84/0.94, 0.17). Four black-to-white swings in 12 f, a 3-frame period (10 Hz).
- Other full-frame bright events: white-outs n64–67 (4 f, mint-tinted, 79–89% of pixels above 0.9), n94–97 (4 f), n451–460 (10 f, fading); single white frames n130 and n528; one dark frame n536 (luminance 0.65 → 0.21 → 0.64).
- Spacing of cluster starts: 78 f (A→B), 234 f (B→C).
- Per second: upward luminance jumps ≥ 0.2 between consecutive frames: 26 in total, at most 5 in one second; jumps ≥ 0.4: 13 in total, at most 4 in one second; 48 black/white or white-out frames in total, at most 13 in one second.

**V3 [MEASURED]** (barrage n259–300, 8.60–9.97 s)
- Cluster 1, n259–263 (5 f): white burst on black, three different drawings of 1 f each, then 2 f posterised blue/cyan/white on black.
- Normal picture n264–273 (10 f).
- Cluster 2, n274–282 (9 f): white on black 2 f, blue posterised 1 f, **red/yellow/black inverted frame 1 f (n277)**, blue posterised 2 f, black/white 2 f, blue 1 f.
- Normal picture n283–288 (6 f).
- Cluster 3, n289–300 (12 f): thin white cross on black held 2 f, thicker 1 f, black bands on white held 2 f, pure white 1 f (luminance 0.98), blue posterised with black silhouettes held 2 f, black/white silhouettes 3 f, colour returning 1 f.
- Cluster starts are 15 f apart (n259, n274, n289). 26 of 42 frames are stylised; the worst one-second window (n271–300) holds 21 stylised frames.
- Separate grey-white vignette flash n169–171 (3 f, identical frames, saturation 0.06).
- Upward luminance jumps ≥ 0.1: at most 8 in one second; ≥ 0.2: at most 2.

**V4 [MEASURED]**
- n88–90 (3 f, one drawing per frame): black shapes on white (80% of pixels above 0.9), mixed black/white shards, white starburst on dark grey. Saturation 0.02–0.23.
- n232–233: bloom flash, not white (luminance 0.09 → 0.34 → 0.40).
- n303–305 (3 f): pale pink wash (luminance 0.68, 0.67, 0.58; about `#EEE0F4`), caster silhouette kept in magenta.
- n396 (1 f): greyscale frame (saturation 0.01, luminance 0.58) inside the final explosion.
- Final explosion flicker n370–377: luminance 0.26, 0.27, 0.15, 0.22, 0.22, 0.13, 0.21, 0.31 — two frames bright, one frame dark, the same 3-frame period as V5 cluster C.
- Spacing: 144 f, 71 f, 93 f. At most one cluster per second; at most 2 upward jumps ≥ 0.2 per second.

**V1 [MEASURED]**
- No black/white frames and no white-outs (0 frames with more than 50% of pixels above 0.9).
- Flat green frames instead: 0.50 s (1 f, green fill about `#17FF40`–`#3CFF63` with a black silhouette), 1.90 s (1 f, 99% of the frame), 5.32 s (1–2 f); a 3 f bright wash at 4.87 s; a 15 f bright green field from 3.48 s.
- 2–3 f on a black background with speed lines at 2.58–2.65 s (47–51% black).
- Spacing: 42 f, 47 f, 42 f, 14 f. At most 2 flashes in one second.

**V2 [MEASURED]**: none. No luminance jump ≥ 0.1 between consecutive frames anywhere in the clip.

Summary of what stays visible in impact frames [MEASURED by eye]: character silhouettes as flat shapes (V1, V3 cluster 3, V4 pink wash, V5 A–C); scene geometry such as the floor grid (V5); the effect shape itself as a white burst or cross (V3, V4); ink splats (V5 B).

### Inferences
- [SYN] The frames look like a post-process (threshold or posterise of the rendered shot, with polarity inverted every 1–2 f) rather than hand-drawn cards, except V3 clusters 1–2 and V4 n88–90, which are drawn shapes.
- [SYN] "Two on, one off" at 30 fps is a recurring strobe pattern (V4 and V5).

### Gaps
- Chromatic offset and radial blur are visible on some frames (V3 n298–300, V5 rush shot) but were not quantified.
- Relative-luminance flash thresholds used in accessibility standards were approximated with mean-frame luminance; no formal photosensitivity test was run.

---

## 5. Colour

### Takeaway
Each piece uses one dominant hue plus near-white; three of the four cinematics flood the whole world with that hue for seconds at a time rather than desaturating it. The gameplay skill (V2) leaves the world untouched and uses almost no pure white.

### Cited Findings
Hex values are median-cut palette entries of representative frames [MEASURED]; "est." values are by eye [ESTIMATED].

| | Core | Body | Accent / dark | Background grade | Pure white (luminance > 0.9) |
|---|---|---|---|---|---|
| V1 | `#E6FFF0`, `#D2FFE9` | `#31E750`, `#47EE56`, `#3EDE5E` | `#22822E`, `#186223`, black silhouettes `#030704` | Whole frame green; flat flash `#17FF40`–`#3CFF63` | 9–24% of the frame in sphere shots; 0% in the flat flashes |
| V2 | `#B3C8ED`, `#BCD2F0` | `#72A5E8`, `#568DD2` | Indigo `#303E72`, `#2D3D70`; violet lines est. `#3A4AAD`; dark navy shards | World unchanged (sky `#2394D8`, ground `#476187`) | 1–3% |
| V3 small hits | `#A8F2EF`, white | `#57C9E5`, `#8DC0CB` | Fire rim est. `#F0A030` with hot centre `#EBDFD0` on the big ring | World unchanged (dusk purple `#8F6990`, `#150E19`) | 0–6% |
| V3 finisher | white | `#60B3BE`, electric blue est. `#0000F0` in posterised frames | one frame red `#C60206` + yellow `#E6EC27` | Teal-navy `#0B2C4F`, `#14456C`, `#061425` | 17% in bright frames; 53–100% in impact frames |
| V4 | pale lilac `#BA83D2` to white-pink `#CC9ECF` | Purple `#4E1673`, `#783C92`, `#AD64BE` | Magenta phase `#680148`, `#9B469C`; red rim `#410017` | Near-black navy `#01020B`, `#0B0B21` throughout | 0% except the impact frames (79% and 19%) |
| V5 | `#FCFFFE` | Mint/teal `#62F6BD`, `#64D9AA`, `#80FEDE`, `#9AFADA` | Dark green outlines `#1A381D`; black speed streaks; void colours green `#61C26C`, cyan `#35EBE2`, plus yellow and red | Daylight world unchanged (`#5F6A7B` floor) except the void (`#000000`) | 22% at the opening swirl; 80–90% in white-outs |

World tint or monochrome periods [MEASURED from dominant-hue runs, confirmed by eye]:
- V1: green is the dominant hue from 0.15 s to the end (10.3 s, 98% of the clip). Mean saturation 0.65 (10th–90th percentile 0.55–0.80). A greyscale moment of about 4 f at 0.63–0.75 s.
- V2: none.
- V3: teal/blue world from about n151 to n314 (164 f = 5.5 s, 42% of the clip) [start ±3 f ESTIMATED].
- V4: the stage is dark navy throughout; purple flood during the first barrage (n232–285, 54 f) and magenta/red flood during the second (n306–332, 27 f).
- V5: black void 75 f (n359–433); greyscale background 10 f (n434–443); otherwise daylight. Mean saturation over the clip only 0.30.

Phase colour shift: V4 moves purple → magenta/red → white-pink over its three attack beats; V5's void cycles through five hues; V1 and V2 keep one hue from start to end. [MEASURED]

### Inferences
- [SYN] "World tint" in these references means replacing the world with a saturated single-hue grade (or with black), not lowering saturation while keeping local colour.
- [SYN] Dark outlines on bright shapes (V5 beams, V2 navy shards, V1 black cracks) provide the value contrast; white is kept for the core and for flashes.

### Gaps
- Colour values come from compressed social-media video; treat hex values as ±10 per channel.

---

## 6. Element inventory per effect

### Takeaway
A gameplay hit uses 3–4 kinds of element at once; the heavy skill uses 6–7; cinematic peaks use 6–10, and add camera and screen devices that the gameplay effects never use.

### Cited Findings
All counts [ESTIMATED] by eye from the contact sheets unless marked.

| Device | V1 | V2 | V3 small hits | V3 finisher | V4 | V5 |
|---|---|---|---|---|---|---|
| Mesh crescents / swirls | 2–4 | arches: 4–5 hoops in a row | 1–2 | — | 2–3 slash arcs | 2–4, dark-outlined |
| Rings / domes / spheres | sphere + 2–4 orbiting rings; ring tunnel | 2–3 domes, 1 diamond core | 1 disc with fire rim | reticle rings 2–3; tunnel rings | halo ring 1 | swirl vortex; void spheres 1–2 |
| Spikes / shards | ground ring of about 20–30 white spikes; dozens of black shards | about 10–20 navy and white blades | 10–30 shard sprites | — | — | — |
| Flipbook smoke / fire | flames | white mist strip | — | — | — | dust ring, smoke |
| Sparks / stars / motes | few | few | flash star 1; bubbles 1–2 | four-point glint 1 | 20–40 petals and butterflies; bokeh | four-point glints; twinkle star |
| Beams / lightning | pillar 1; black crack lines | — | — | cross flare | 2 lightning pillars; 10–20 streak beams | 5–8 outlined beams; 5–10 light pillars; lightning arcs |
| Ground lines / decals | pool decal | 3–5 streak lines; scorch line | — | — | — | scorch trail |
| Debris | rubble blocks | about 10–20 grey rocks | — | — | — | 10–30 chunks |
| Speed lines / flat speed shapes | radial blur, lines on black | halftone-dot overlay for about 4 f | — | flat white/teal shapes, radial lines, bar wipe | diagonal streaks | radial lines, black vertical streaks, ink splats |
| Full-frame flash / impact frames | yes (tinted) | no | no | yes | yes | yes |
| World grade | yes (whole clip) | no | no | yes | partly | void only |
| Camera cuts / shake | yes | no | camera follows only | yes | yes | yes |
| Strobe intercut | no | no | no | 3 one-frame cuts | no | yes (9 switches in 40 f) |
| Letterbox bars | no | no | no | no | no | no |
| Text / overlay inside the effect | no | no | no | no | no | no |
| Kinds on screen at a peak | 8–10 | 6–7 | 3–4 | 5–7 | 6–8 | 6–9 |

- V4's Explorer confirms flipbook textures and mesh flipbooks as asset groups (section 1). [MEASURED]
- V2's logos state the tool chain Roblox Studio + After Effects + Blender; which element came from which tool is not visible. [MEASURED that the logos are present]

### Inferences
- [SYN] Mesh shapes carry the silhouette in all five clips (crescents, domes, hoops, pillars, spikes); sprites are the small secondary layer. This matches a "mesh primary, sprite secondary" split.

### Gaps
- Whether a given shape is a mesh or a flipbook sprite was judged by its 3D parallax and could be wrong for flat shapes seen head-on.
- Simultaneous particle counts could not be measured.

---

## 7. Motion character

### Takeaway
Effect shapes update every frame (smooth), and bursts appear at near-full size in one frame. Stepped, held drawings were found only inside impact-frame clusters (1–2 f holds) and in two-on/one-off strobes.

### Cited Findings
- V2, static camera: change between consecutive 30 fps samples during the effect has a median of 0.0198 with only 18% of samples near zero and no two-frame periodicity (lag-1 autocorrelation 0.83, lag-2 0.79). The effect is not animated on twos. [MEASURED]
- V3 E6 ring: effect area changes every frame during its 14 f hold (7.8, 7.8, 7.4, 8.2, 9.4, 8.1, 5.6, 6.2, 6.6, 6.8, 9.0% of the frame). [MEASURED]
- Held drawings: V3 n289–290, n292–293 and n295–296 are identical pairs (2 f holds); other impact drawings last 1 f. V5 clusters use 2 f white + 1 f black. [MEASURED]
- Scale-up: 81–88% of peak size in the first frame, then 4–8 f to the maximum (V2 release, V3 E1). The V3 ring grows to full size in 4–5 f. V2's first burst grows over 8 f. [MEASURED]
- Lifetimes: V3 shards 9–14 f; V5 dust and debris 9 f after the ground burst, flying chunks about 20 f in the aftermath; V2 debris about 35 f, mist strip about 15 f plateau, scorch 85 f; V4 petals more than 60 f. [MEASURED for V2 and V3; others ESTIMATED]
- Isolated duplicated frames: 16 two-frame holds in V5, 7 in V3, 4 in V4, scattered and not on hit frames; consistent with dropped frames in capture rather than intended hit-stop. [MEASURED]

### Inferences
- [SYN] Use full frame rate for particle and mesh motion; reserve stepped timing for screen-level impact drawings.

### Gaps
- Spin rates of rings and swirls were not measured.
- A flipbook that steps every 2 f inside a moving particle would not be detected by whole-frame statistics, so stepped flipbooks cannot be ruled out.

---

## 8. Screen coverage and readability

### Takeaway
Light hits cover 5–9% of the frame; the heavy gameplay skill peaks at 42–50%; cinematic peaks fill the frame. The character stays readable in the gameplay effects and becomes a deliberate silhouette in the cinematics.

### Cited Findings
- V2: pixels differing from the clean background peak at 50% (side view) and 42% (rear view); above 20% of the frame for 68 f in the side view. The target is a tiny marker and is hidden at the peak. [MEASURED]
- V3 small hits: 5.2–6.9% of the frame (cyan and white pixels); big ring 7–9% by the same measure, about 25% of the frame including its fire rim. The character stays visible. [MEASURED; ring total ESTIMATED]
- V5 opening: 28% in the first frame, then 71% and a 4 f white-out. [MEASURED]
- V1: 65–99% of pixels are bright or saturated in most shots; the caster is shown as a black silhouette for about 25 f (4.00–4.83 s). [MEASURED]
- V4: 9–19% bright or saturated in normal shots, 50–84% in flash frames; the caster is small but readable against the dark stage in most shots. [MEASURED]

### Inferences
- [SYN] A dark stage (V4) or a hue-flooded world with black silhouettes (V1) is how the cinematics keep the subject readable at full-frame coverage.

### Gaps
- V2 was recorded from far away with no player camera, so its coverage at a normal gameplay distance is unknown and would be higher.

---

## 9. Aggregate calibration ranges

### Takeaway
The samples are small (five clips, 7 skill effects, 61 shots), so the ranges below are calibration hints, not norms.

### Cited Findings
All values in 30 fps frames unless stated. [MEASURED] inputs come from sections 2–4.

| Quantity | Min | Median | Max | Samples |
|---|---|---|---|---|
| Light skill / combo hit length | 10 | 12.5 | 22 | 6 effects, all from V3 |
| Heavy multi-stage skill length | 144 | — | 144 | 1 effect (V2), measured in two views |
| Cinematic length | 178 (5.9 s) | 374 (12.4 s) | 643 (21.4 s of action in V5) | 4 clips; V1 is a lower bound |
| Shot length | 3 | 19 | 100 | 61 shots (V1 16, V3 13, V4 11, V5 21) |
| Shot length per clip (median) | V1 12 | V3 12 | V4 24, V5 27 | same |
| Shots per second of cinematic | 0.76 (V4) | — | 2.2 (V3 finisher) | 4 clips |
| Build-up before a hit | 4 | 35 | 63 | 9 hits (4, 9, 11, 12, 35, 37, 59, 59, 63) |
| Quiet beat directly before a big hit | 3 | 12 | 37 | 3 hits |
| Single impact drawing hold | 1 | 1 | 2 | about 60 drawings in V3, V4, V5 |
| Impact / flash cluster length | 1 | 3 | 14 | 13 clusters (V1 4, V3 3, V4 3, V5 3) |
| Black/white cluster length | 3 | 9 | 14 | 7 clusters (V3 3, V4 1, V5 3) |
| Clusters per cinematic | 3 | 3 | 4–5 | 4 clips |
| Gap between cluster starts | 14 | 71 | 234 | 11 gaps |
| Upward luminance jumps ≥ 0.2 in one second | 0 (V2) | 2 | 5 (V5) | 5 clips |
| Black-to-white swings in the densest second | 0 | — | 4 in 0.4 s (V5) | 5 clips |
| Stylised or white-out frames in one second | 0 | — | 21 (V3) | 5 clips |
| Hold of stepped animation | 1 | 1–2 | 2 | impact drawings only |
| First-frame size of a burst | 81% | — | 88% | 2 bursts |
| World hue flood / void duration | 10 | 64.5 | 309 | 6 periods in 4 clips |
| Peak screen coverage, gameplay effects | 5% | — | 50% | 7 effects |
| Element kinds at once, gameplay | 3 | — | 7 | [ESTIMATED], 7 effects |
| Element kinds at once, cinematic peak | 5 | — | 10 | [ESTIMATED], 4 clips |

### Inferences
- [SYN] Suggested starting values for the tool: light hit 10–22 f; heavy two-burst skill up to about 150 f with the main release around 40% of the length; cinematic 6–15 s with shots of 9–27 f and one long charge shot of 54–63 f; impact drawings of 1–2 f in clusters.

### Gaps
- No sample of a mid-weight single-burst gameplay skill (30–90 f) exists in the set, so the gap between 22 f and 144 f is unmeasured.
- All five clips are showcase work, which favours spectacle over in-game restraint.

---

## 10. Comparison with the project's assumptions and rules

### Takeaway
The references agree with the project on light-hit length, 1–2 f impact drawings, silhouette-preserving two-value frames, "no screen effects on gameplay skills" and three clusters per cinematic. They differ on flash rate, cluster length, hit-stop, world-tint style and length, letterbox, and the length and peak coverage of a heavy skill.

### Cited Findings
Compared documents: `/home/user/RGVFX-Claude/research_notes/Riset mastering VFX Blender After Effects/art_direction_principles.md` (items marked [SYN] there), `/home/user/RGVFX-Claude/plugins/rgvfx/skills/vfx-enhance/references/timing.md`, `.../tiers.md`, and the flash rules R17 / U15 / C02 (at most 3 full-screen flashes per second, impact frame 1–4 f).

**Where they agree**

| Reference statement | Measured |
|---|---|
| timing.md: slash 17 f, hit_spark 9 f, heal 30 f | V3 light hits 10–22 f, median 12.5 |
| timing.md: 2–5 f anticipation for fast attacks, 0 f for hit-sparks | V3 E1 4 f glint; E2 none |
| timing.md: flash / hit-star lives 1–3 f | V3 star 1 f; V5 dust flash 1 f |
| timing.md: core lives 5–10 f | V3 peaks 5–7 f |
| timing.md: decal fades last | V2 scorch outlives everything, 85 f after release |
| timing.md: ring reaches 80% of size in the first third | bursts reach 81–88% in the first frame (faster than stated) |
| tiers.md: T4 adds sub-bursts (2–3 waves) and lingering residue | V2 has 2 bursts and a 62 f residue |
| tiers.md: T5 = intro → climax → outro, camera choreography, colour shift between phases | V1, V4, V5 structure; colour shift in V4 and V5 (not V1) |
| Rules: impact frame 1–4 f | each drawing 1–2 f |
| art_direction §6: impact frame is two values, silhouettes kept as flat shapes, second frame may be the inverse | V5 A–C, V4 n88–90, V3 cluster 3 |
| art_direction §6: black + one saturated non-red hue allowed | V1 green + black; V3 blue/cyan posterised frames |
| art_direction §6: gameplay skills T1–T3 use no impact frames | V2 and V3 small hits: none |
| art_direction §6: T5 has at most 2–3 clusters, largest near the final hit | 3 black/white clusters in V3 and V5; 3 events in V4 |
| art_direction §7: gameplay skill leaves the camera alone; cinematic owns it | V2 static; V1, V4, V5 camera-owned |
| art_direction §7: average shot 0.5–1.0 s | median shot 19 f (0.63 s); per-clip medians 12–27 f |
| art_direction §7: multi-hit = 3–5 rapid cuts of 3–6 f | V5 strobe intercut, switches every 2–5 f (9 switches) |
| art_direction §7: aftermath shot 24–45 f | V5 33 f; V4 33 f; V3 74 f (longer) |
| art_direction §4: pure white limited to a small core | V2 1–3% of the frame; V3 small hits 0–6% |

**Where they differ**

| Reference statement | Measured | Note |
|---|---|---|
| Rules R17 / U15 / C02: at most 3 full-screen flashes per second | V5: 4 black-to-white swings in 0.4 s, 5 jumps ≥ 0.2 in a second. V3: 21 stylised frames in a second. V1 (2) and V4 (2) are within the limit | The limit is a safety rule; two of four cinematic references break it |
| Rules: impact frame 1–4 f (if read as the whole event) | clusters 3–14 f, median 9 f for black/white clusters | Define the limit per drawing, and add a separate cluster length |
| art_direction §6: T4 = 1 cluster of 1–2 frames | shortest black/white cluster is 3 f | — |
| art_direction §6: clusters spaced ≥ 30 f apart | V3: 15 f apart. Others 42–234 f | — |
| art_direction §6: no saturated red as a flash state | V3 n277 is a red/yellow frame for 1 f | Keep the rule; note the reference breaks it once |
| timing.md and art_direction §2: hit-stop 2–8 f (up to 10–16 f for finishers) | no frozen frames at any hit | The cluster replaces the freeze in these clips |
| art_direction §7 beat 6: 2–4 f impact frames + 6–10 f hit-stop | 3–14 f of impact frames, 0 f hit-stop | — |
| art_direction §4: world tint = environment saturation 0–20% for 10–40 f, character and effect in full colour | saturated single-hue flood (mean saturation 0.65 in V1) or black void, lasting 27–309 f; greyscale only for 3–10 f | Add a "hue flood" mode and allow seconds, not frames |
| art_direction §7: letterbox bars on the trigger | none in 5 clips | — |
| art_direction §7: finisher 6–15 s | 5.9 s, ≥ 10.5 s, 14.4 s, 21.4 s | V5 is above the range |
| art_direction §7: no shot under 3 f except impact frames | V3 has three one-frame cuts; V4 a 2 f whip; V5 switches of 2 f | — |
| art_direction §7: shots shrink toward the impact, longest shot after it | the longest shots are the charge (V1 59 f, V4 63 f) before the hit; V4's final shot (100 f) holds hit and aftermath together | — |
| art_direction §7 beat 4: anticipation hold 4–8 f | 3 f, 12 f, 37 f | Wider range |
| art_direction §1 table C (punch / haymaker total 18–30 f) | V2, a showcase titled as that archetype, runs 144 f with two bursts | 5–8 times longer; ring/dome life 20–30 f vs 5–8 f; debris about 35 f vs 12–24 f |
| timing.md templates: longest one-shot is summon at 90 f | V2 144 f | Outside every template |
| timing.md T02: impact starts within 25% of total | V2's main release is at 41% (59 of 144 f); its first hit is at about 6% | Passes only if the first hit is the `impact` and the release is a later burst |
| timing.md: impact phase 5–10% of total | peak hold 16% (V2), 36–64% (V3 hits) | Peaks are held longer |
| timing.md: dissipation 65–80% of a one-shot | 43% (V2), 29–64% (V3 hits) | Shorter tails |
| art_direction §8: peak coverage ≤ 35% for T4 gameplay | V2 42–50% from a distant camera | — |
| art_direction §4: one hot spot, ≤ 5–10% of the area at ≥ 90% value | cinematics: 9–24% in normal shots, 80–90% in white-outs | Holds for gameplay only |
| art_direction §2: hand-drawn primary at 12–15 drawings per second (2 f holds) | effect shapes change every frame; 2 f holds only in impact drawings | — |
| tiers.md: T5 has 15–24 layers | a cinematic is 11–24 shots, each with its own 5–10 element kinds | A single layer cap does not describe a multi-shot piece |

### Inferences
- [SYN] Keep the 3-per-second flash limit as the shipped default and treat the reference look as an opt-in: one cluster of 3–5 f with at most three polarity changes (for example white 2 f, black 1 f, white 2 f) stays inside the limit and keeps the two-on/one-off rhythm.
- [SYN] Split the "impact frame" rule into two numbers: drawing hold 1–2 f and cluster length 3–12 f.
- [SYN] Add a heavy-skill template of about 120–150 f with two bursts (first hit at 5–10%, release at about 40%, residue about 60 f), and budget cinematics per shot instead of with one layer cap.
- [SYN] Model world tint as a hue flood or blackout with a duration in seconds, and make letterbox optional rather than a default.
- [SYN] Treat hit-stop as optional for cinematics; the measured substitute is the impact-frame cluster followed by a quiet aftermath shot.

### Gaps
- Camera shake amplitude, field-of-view change and speed ramps in the project tables could not be checked against the footage.
- Emitter, light and alive-particle budgets in `tiers.md` cannot be verified from video.
- Five clips from showcase creators are not evidence of what is safe or comfortable in a live multiplayer game; the flash findings describe style, not a recommended limit.
