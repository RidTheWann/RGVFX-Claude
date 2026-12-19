# Project Style Profile (`RGVFX/style.json`)

Content and style are separate. The request decides *what* the effect is (branch, element, tier); the project's style profile decides *how the whole game's effects look*, so that twenty effects made on twenty days feel like one family. The profile lives at `RGVFX/style.json` in the user's project folder and is reused by every effect.

**Precedence: explicit user words beat the profile, and the profile beats the built-in defaults.** If the profile says `stylized_toon` and the user asks for "a realistic explosion", this effect is `realistic`; the profile file is not changed.

## Fields

All fields are optional except `style`. Unknown fields are ignored.

| Field | Type | Values | Effect on the spec |
|---|---|---|---|
| `style` | string | `stylized_toon` `anime` `semi_real` `realistic` `pixel` `low_poly` | Sets `spec.style` when the user states none |
| `palette_overrides` | object | element → `{core, mid, edge, smoke}`, each `#RRGGBB` (`smoke` may be `null`); partial objects allowed | Replaces those stops of the element's row in `elements.md` |
| `team_colors` | object | name → `#RRGGBB`, e.g. `{"red_team": "#E5484D"}` | Reserved hues: used only when the request names that team or faction; other effects steer away from them |
| `shape_rules` | [string] | Short rules, e.g. `"no perfect circles"`, `"three-point stars only"` | Applied to shape choices and copied into `acceptance` when relevant |
| `noise_density` | string | `low` `medium` `high` | How much secondary detail: see below |
| `outline` | string | `none` `thin` `bold` | Whether shapes carry a dark alpha outline or backing |
| `references` | [string] | Game names, file paths or links the user gave | Mentioned in the brief as the look target; never fetched or copied |

```json
{
  "style": "anime",
  "palette_overrides": {"fire": {"mid": "#FF4D2E", "edge": "#8A1020"}},
  "team_colors": {"red_team": "#E5484D", "blue_team": "#3E63DD"},
  "shape_rules": ["sharp crescents, no round blobs", "impact stars have four points"],
  "noise_density": "low",
  "outline": "thin",
  "references": ["Genshin Impact elemental bursts"]
}
```

## What each setting changes

| Setting | Value | Design consequence |
|---|---|---|
| `style` | `stylized_toon` | Hand-shaped silhouettes, 2–4 flat values, saturated gradient, few clean particles |
| | `anime` | Hard edges, impact frames, held frames on twos (patch AE04), speed lines, strong white core |
| | `semi_real` | Soft erosion, more smoke, moderate saturation, sim-based flipbooks |
| | `realistic` | Natural colour, long smoke, small sparks, no outlines; least suited to Roblox, keep the hierarchy |
| | `pixel` | Stepped animation (8–12 fps holds), no soft gradients, 3–4 colour ramps, small textures (256–512) |
| | `low_poly` | Faceted shards and flat-shaded shapes, few large particles, no soft smoke |
| `noise_density` | `low` | Secondaries at the bottom of the tier's layer range; spark counts −30%; no smoke unless the branch needs it |
| | `medium` | The tier's defaults |
| | `high` | Top of the layer range; second spark size; still exactly one primary |
| `outline` | `none` | Additive shapes only |
| | `thin` | A dark alpha backing under the primary (patch R04) |
| | `bold` | Backing on the primary and on large secondaries; counts toward the layer budget |

`noise_density` never overrides the tier's hard budget, and never raises the noise of loops and telegraphs above "low-noise" (patch U13).

## Using the profile

| Situation | Action |
|---|---|
| `RGVFX/style.json` exists | Read it before stage 1. Apply it silently; mention "style from your project profile" once in the brief |
| No profile, first effect in this project | Make the effect with defaults (`stylized_toon`, `medium`, `none`), then offer once to save a profile: propose the values inferred from this effect and ask the user to confirm or correct them |
| No project folder (chat only) | Skip the profile; record the style as an assumption |
| User words conflict with the profile | User words win for this effect; record `{field, value, reason: "user request overrides the style profile"}` in `assumptions` |
| User asks to change the game's look ("make everything more anime") | Offer to update `style.json`; change it only when they confirm |
| Profile has an invalid value | Ignore that field, use the default, and say so under "What I assumed" |

## Recording it in the spec

The profile is not copied into `spec.json`. Its results are: `spec.style`, the `palette` values, shape choices in the layers, and `assumptions` entries. A value taken from the profile is recorded with the reason `"from the project style profile"`, so the user can see where it came from; a value the user stated is not an assumption and is not listed.

## Creating a profile

Ask at most these three things, in one message, only when the user accepts the offer:

1. Overall style: toon, anime, semi-real, realistic, pixel or low-poly?
2. Any team or faction colours that must stay reserved?
3. One or two games or images the effects should feel like?

Everything else starts at the defaults (`noise_density: "medium"`, `outline: "none"`, no overrides) and is refined later from the user's corrections: when a user corrects the same thing on two effects ("less particles", "darker red"), offer to store it in the profile.
