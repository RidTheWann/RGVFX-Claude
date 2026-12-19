# Elements: Palette, Shape, Motion

Stage 2 reference. An element decides the colour gradient, the shape language and the motion character. Hex values are starting points; a colour the user names replaces the matching stop, and a project style profile (`style-profile.md`) may override any of them.

## How the palette is used

- Textures are authored **grayscale/white**; colour comes from the `Color` ColorSequence over each particle's life (patch U04). One texture then serves every element.
- `palette.core` = hottest, brightest stop (core layers start here). `palette.mid` = the dominant hue the effect is remembered by (body layers). `palette.edge` = darkest saturated stop (where particles end). `palette.smoke` = alpha-blended residue or dark backing, `null` when the element leaves none.
- The **extra stop** sits between core and mid in a ColorSequence for a smoother hue shift, e.g. fire core layer `[[0,"#FFF7D6"],[0.4,"#FFC23A"],[1,"#FF6A13"]]`.
- Typical sequences: core layer = core → extra → mid · body = extra → mid → edge · secondaries = core → mid (short life) or mid → edge (embers) · smoke = flat `smoke`.
- Pure `#FFFFFF` belongs to core, flash and hit-star layers only; never to a `body` layer (checker `V01`, patch U02). Below T4 only the primary and a flash of about 3 frames touch it; other layers start from a tinted near-white such as `#EAFAFF` (ice), `#F4F0FF` (lightning), `#FFF3D6` (fire) (checker `V02`). Full white on many layers is what an ultimate earns.

## Palette table

| Element | Core | Mid | Edge | Smoke | Extra stop |
|---|---|---|---|---|---|
| fire | `#FFF7D6` | `#FF6A13` | `#B3200A` | `#2B2220` | `#FFC23A` |
| ice | `#FFFFFF` | `#5CC8F2` | `#2E6FA8` | null | `#BFF3FF` |
| lightning | `#FFFFFF` | `#E6E0FF` | `#8A7CFF` | null | `#6FE8FF` (cyan variant of mid) |
| poison | `#E8FF6B` | `#8BE03A` | `#3F8F2A` | `#2A3A1A` | `#9B4DFF` (small purple accent) |
| water | `#FFFFFF` | `#2D9CDB` | `#1B4F8A` | null | `#9FE7FF` |
| earth | `#D9C3A0` | `#8C6A46` | `#4A3426` | `#4A3426` (dust) | none |
| wind | `#FFFFFF` | `#D8F6F0` | `#D8F6F0` | null | none (fade by transparency) |
| holy | `#FFFFFF` | `#FFD35A` | `#F2A93B` | null | `#FFF1B0` |
| shadow | `#E9D8FF` (rim) | `#7A3CFF` | `#2B0B4F` | `#0A0610` | none |
| arcane | `#FFFFFF` | `#B14DFF` | `#3D1A8F` | null | `#FF9CF2` |
| nature | `#F3FFD6` | `#9BE564` | `#3FAF4F` | null | `#24703A` (dark leaf end) |
| tech | `#FFFFFF` | `#18B8FF` | `#0A3D7A` | null | `#7FF9FF` (orange variant `#FF8A00`) |
| neutral | `#FFFFFF` | `#E8E4DA` | `#9A958C` | `#3A3836` | none |

`neutral` = physical, element-less effects (steel slash, dust hit, generic impact): warm greys, carried by shape and timing.

## Shape and motion table

| Element | Shapes and textures | Motion character | Blend |
|---|---|---|---|
| fire | Teardrop flame licks, soft blobs, ember dots and streaks, smoke puffs | Rises (buoyant), turbulent, fast flicker; embers drift up with drag | Additive flames over alpha dark smoke |
| ice | Angular shards, hex crystals, frost-crack decal, cold mist | Snaps in sharply, falls out slowly; little turbulence; shards fall | Mostly alpha, additive glints |
| lightning | Jagged branching bolts, arc beams, spark dots | Instant, jittery; a new bolt shape every 1–2 f with blank frames between | Additive |
| poison | Bubbles, drips, goo splats, sickly cloud | Slow, bubbling, downward drips, lingering cloud | Alpha-heavy |
| water | Splash crowns, droplets, ripple rings, foam | Arcs under gravity, ring ripples | Alpha with additive highlights; LightInfluence > 0 |
| earth | Rock chunks, dust clouds, crack decals | Heavy: short upward burst then gravity; dust lingers low | Alpha only, never additive |
| wind | Thin streak lines, swirl ribbons, leaves | Fast curving arcs and spirals at low opacity | Alpha; carried by motion, not value |
| holy | God-ray cards, rings, halos, feathers, soft orbs | Descending pillar then rising motes; slow and calm | Additive, soft, gold accents |
| shadow | Tendrils, wispy smoke, cracks, inverted rims | Inward pull, slow creep, sudden snaps | Alpha dark body plus a thin bright additive rim |
| arcane | Runes, glyph circles, star sparkles, swirls | Orbiting, counter-rotating rings, spirals | Additive |
| nature | Leaves, petals, vines, pollen motes | Gentle upward drift, swaying, slow tempo | Alpha leaves, additive pollen |
| tech | Hex grids, scanlines, hard-edged rings, glitch blocks | Precise, stepped, linear-snapped, glitch flicker | Additive, crisp edges |

## Birth, motion, death

Hand-drawn effects animators describe each element by how it is born, moves and dies. A recolour does not change this; the shape and timing must.

| Element | Born | Moves | Dies |
|---|---|---|---|
| Fire | Grows from a fixed, heavy base | A wave travels base → tip; big, medium and small tongues, never twins; tips pinch and twist | Pieces break off the tips, shrink and vanish within a few frames |
| Smoke | Blasts out over 3 frames | The rim expands ever slower; volumes roll over themselves | A hole opens in the core, gaps reach the rim, small bits shrink away |
| Water | A directional sheet, thick leading edge | Rises, hangs, falls; a smaller second jet about 12 f later | Holes grow in the sheet, it breaks into strings of drops |
| Lightning | Pops on fully formed, thick at the source, forks taper | A new drawing every frame, with blank frames between | Flickers off; a thin afterglow copy holds about 4 f |
| Explosion | Shrinks for 1 f, then full blast in 1 f | Violent push for 3–6 f, then a strong ease-out | Smoke swallows the fire; debris falls, small pieces faster and farther |
| Hit | Radial lines pull inward | One dark or inverted frame, one flash, then the burst | Lines break up, shrink and pop away |
| Slash | One anticipation frame | The whole arc is there in 1–2 f, tapered at both ends | Thins from the tail and breaks into pieces |
| Ice | Grows in steps | Stops dead, no overshoot | Shatters into shards, or holds |

The last three rows are project defaults; no named teacher covered slashes, ice or wind. Debris reads best as a few hard-edged chunks, with one or two flung far beyond the rest.

## Shape language

| Shape | Reads as | Use for |
|---|---|---|
| Sharp, angular, spiky | Danger, aggression, speed | Attacks, lightning, crits, shadow |
| Round, soft, bubbles | Safety, healing | Heals, shields, pickups, water |
| Squares, hex grids | Stability, constructed | Tech shields, barriers, UI |
| Spirals, inward motion | Gathering power | Charge-ups, portals, arcane |
| Upward motion | Buff, release | Heals, buffs, holy |
| Downward motion | Debuff, weight | Curses, poison drips, slows |

## Value and colour rules

| Rule | In practice |
|---|---|
| One primary | The primary layer has the highest value, sharpest silhouette and highest opacity; secondaries are dimmer, blurrier, more transparent |
| Body in mid values | No 0% black and no 100% white in the body; the peak is reserved for the 1–3 f flash or the core |
| One dominant hue | `palette.mid` drives the theme; neighbouring hues support it; a complementary accent is desaturated, low-opacity and only on a secondary |
| Works without Bloom | The hot spot reads from value contrast alone; darken what sits behind it instead of adding glow |
| Hue-shift over life | Hot → cool or light → dark along the gradient; no layer is a flat single hue except smoke |
| Leading edge | Brightest, highest-contrast area sits at the front of slashes and projectiles, next to a dark low-detail tail |
| Dark needs a rim | Shadow, earth and smoke-heavy effects are alpha-blended and need a thin bright edge to read |
| Additive needs a backing | On bright skies or snow, additive washes out; add a dark alpha layer under the core (patch R04) |
| Bigger threat, bigger read | More damage = bigger, brighter, more saturated; never the reverse |

## Collisions to avoid

| Pair | Keep them apart by |
|---|---|
| heal/nature vs poison | Poison shifts yellow, uses bubbles and downward drips; heal/nature is cleaner green with leaf/plus shapes rising |
| ice vs water | Ice is angular and static; water is round and arcs with gravity |
| lightning vs holy | Lightning is jagged, violet/cyan and flickers; holy is round, gold and slow |
| shadow vs arcane | Shadow is dark-bodied with a rim and pulls inward; arcane is bright additive with glyphs |
| fire vs holy | Fire is turbulent with a red edge and smoke; holy has no smoke and stays gold |
| Team colours | Colours listed in the style profile's `team_colors` are reserved; do not use them for an unrelated element |

## Mixed and unusual requests

| Request | Handling |
|---|---|
| Two elements ("fire and ice") | The first-named or dominant one sets `element` and `palette.mid`; the other appears as a secondary layer and accent colour |
| Coloured variant ("blue fire") | Keep the element's shape and motion; swap the hue of mid/edge/extra and keep the near-white core |
| Element not in the list ("blood", "sand", "music") | Pick the closest for shape and motion (blood → water, sand → earth, sound → wind), set the user's colour, record the mapping in `assumptions` |
| The element's `mid` is near-white (lightning, holy) | Only the primary uses core and mid; secondaries take the edge or accent colour, so one hot spot remains |
| No element stated | The element the subject implies if it has one (grenade → `fire`); otherwise `arcane` for magic, `neutral` for physical; record it as a default |
