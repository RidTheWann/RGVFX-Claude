# After Effects recipes

Files in `recipes/ae/`: `rgvfx_lib.jsx` (helpers) and three recipes. Never send a recipe file as is: render it first, which prepends the library and fills in the configuration.

```
python <skill>/scripts/render_jsx.py <recipe> --cfg <cfg.json> --out <out.jsx>
```

Then run the rendered `.jsx` with the server's code tool (`run_jsx`, `ae_do` with `op: "eval.run"`, or `execute-script`), one recipe per call. Each returns a JSON report string:

`{"created": [...], "updated": [...], "missing_effects": [...], "warnings": [...], "errors": [...], "notes": [...], "info": {...}}`

A non-empty `errors` means the recipe stopped early: fix the cause and re-run it. Optional CFG keys: `report_path` (also writes the report to a file, for hand-off mode), `fps`; `hitspark`: `step_fps`, `streaks`, `color`; `glow_grade`: `alpha`; `sheet_comp`: `om_template`, `render`.

## Recipes

| Recipe | Required CFG | Makes |
|---|---|---|
| `hitspark` | `effect_id`, `cell_px`, `frames` (`fps` 30) | comp `RGVFX_<id>_hitspark`: shape-layer four-point star and radial streak burst with a glow stack, stepped timing |
| `glow_grade` | `effect_id`, `frames_dir`, `cell_px`, `frames` | imports the PNG sequence in `frames_dir`, adds glow and curves, comp `RGVFX_<id>_grade` |
| `sheet_comp` | `effect_id`, `source_comp`, `grid`, `cell_px`, `frames`, `out_path` (`om_template`) | comp `RGVFX_<id>_sheet`: the source comp tiled row-major from the top-left, queued as one frame to `out_path` |

`spec_jobs.py` writes these CFGs for you, in the right order (`hitspark` or `glow_grade`, then `sheet_comp`).

## Behaviour to rely on

- ExtendScript (ES3). Effects are addressed by matchName, so recipes work in any UI language.
- Find-or-create: comps by name, layers by comment tag `RGVFX:<effect_id>:<role>`. Re-running updates, never duplicates.
- A missing effect is not an error: it is listed in `missing_effects` and the recipe carries on without it. Tell the user what was skipped.
- Dialogs are suppressed while a recipe runs.

## One-time setup: output-module template

Scripts cannot fully define an output format, so `sheet_comp` needs a template named exactly `RGVFX PNG RGBA Straight`:

Edit > Templates > Output Module > New: Format **PNG Sequence**, Channels **RGB + Alpha**, Depth **Millions of Colors+**, Color **Straight (Unmatted)**. Save under that name.

If the template is missing, the report contains the warning `om_template_missing` and nothing is rendered. Walk the user through the setup, then re-run `sheet_comp`.

## After the render

`sheet_comp` queues the sheet but does not render it unless CFG has `render: true` (then a busy queue gives the warning `render_skipped`). Rendering is a separate, confirmed step. A one-frame PNG "sequence" gets a frame number in its file name; rename the file to the name in `out_path` if After Effects added one. Then check the sheet: straight alpha, no black fringe, frame 0 top-left.

## Without a code tool

Hand-off mode: give the user the rendered `.jsx` path, ask them to run File > Scripts > Run Script File, and paste the report back.
