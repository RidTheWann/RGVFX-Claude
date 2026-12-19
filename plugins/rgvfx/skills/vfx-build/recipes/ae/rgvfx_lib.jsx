// RGVFX After Effects helper library (ExtendScript, ES3 only).
//
// render_jsx.py prepends this file to a recipe, so every rendered .jsx is
// self-contained. Rules this file follows (and recipes must follow too):
//   - ES3 syntax and runtime only: no JSON object, no Array.prototype
//     indexOf/forEach/map, no trailing commas, no let/const.
//   - Effects and properties are addressed by matchName, never by display
//     name (display names are localized).
//   - Everything is find-or-create. Layers are found by their comment tag
//     "RGVFX:<effect_id>:<role>", comps by name, effects and shape items by
//     the name this library gave them. Re-running a recipe updates, it never
//     duplicates.
//   - Nothing optional may throw: a missing effect, property or template is
//     recorded in RGVFX_report and the recipe carries on.

// Reset on every run (the script engine may persist between runs).
var RGVFX_report = {
    created: [],          // "comp:<name>", "layer:<tag>", ... made by this run
    updated: [],          // same labels, for items that already existed
    missing_effects: [],  // effect matchNames this AE install cannot add
    warnings: [],         // "code:detail" strings the build skill must act on
    notes: [],            // informational, no action needed
    errors: [],           // the recipe stopped early; nothing after it ran
    info: {}              // verification payload (names, sizes, counts)
};
var RGVFX_undoOpen = false;

// ---------------------------------------------------------------------------
// JSON (ExtendScript has no JSON object)
// ---------------------------------------------------------------------------

function RGVFX_hex4(code) {
    var hex = code.toString(16);
    while (hex.length < 4) {
        hex = "0" + hex;
    }
    return "\\u" + hex;
}

// Quote a string as JSON. Control characters and everything outside printable
// ASCII are written as \uXXXX, so the result survives any bridge or encoding.
function RGVFX_quote(text) {
    var out = "\"";
    var i, code, ch;
    for (i = 0; i < text.length; i++) {
        code = text.charCodeAt(i);
        ch = text.charAt(i);
        if (ch == "\"") {
            out += "\\\"";
        } else if (ch == "\\") {
            out += "\\\\";
        } else if (code == 10) {
            out += "\\n";
        } else if (code == 13) {
            out += "\\r";
        } else if (code == 9) {
            out += "\\t";
        } else if (code < 32 || code > 126) {
            out += RGVFX_hex4(code);
        } else {
            out += ch;
        }
    }
    return out + "\"";
}

// Serialize plain data (null, boolean, number, string, Array, Object).
// undefined and functions are skipped in objects and become null in arrays;
// NaN and Infinity become null.
function RGVFX_json(value) {
    var kind = typeof value;
    var parts, i, key, item;
    if (value === null || kind == "undefined" || kind == "function") {
        return "null";
    }
    if (kind == "boolean") {
        return value ? "true" : "false";
    }
    if (kind == "number") {
        return isFinite(value) ? String(value) : "null";
    }
    if (kind == "string") {
        return RGVFX_quote(value);
    }
    parts = [];
    if (value instanceof Array) {
        for (i = 0; i < value.length; i++) {
            parts.push(RGVFX_json(value[i]));
        }
        return "[" + parts.join(",") + "]";
    }
    for (key in value) {
        if (value.hasOwnProperty(key)) {
            item = value[key];
            if (typeof item != "undefined" && typeof item != "function") {
                parts.push(RGVFX_quote(String(key)) + ":" + RGVFX_json(item));
            }
        }
    }
    return "{" + parts.join(",") + "}";
}

// ---------------------------------------------------------------------------
// Report helpers
// ---------------------------------------------------------------------------

function RGVFX_has(list, item) {
    var i;
    if (!list) {
        return false;
    }
    for (i = 0; i < list.length; i++) {
        if (list[i] == item) {
            return true;
        }
    }
    return false;
}

function RGVFX_pushUnique(list, item) {
    if (!RGVFX_has(list, item)) {
        list.push(item);
    }
}

function RGVFX_warn(text) {
    RGVFX_pushUnique(RGVFX_report.warnings, text);
}

function RGVFX_note(text) {
    RGVFX_pushUnique(RGVFX_report.notes, text);
}

// Record an item as created (isNew) or updated. An item created earlier in
// the same run stays under "created".
function RGVFX_mark(isNew, label) {
    if (isNew) {
        RGVFX_pushUnique(RGVFX_report.created, label);
    } else if (!RGVFX_has(RGVFX_report.created, label)) {
        RGVFX_pushUnique(RGVFX_report.updated, label);
    }
}

function RGVFX_num(value, fallback) {
    return (typeof value == "number" && isFinite(value)) ? value : fallback;
}

// [r, g, b] in 0-1 floats -> [r, g, b, 1]; anything else -> fallback.
function RGVFX_color(value, fallback) {
    var src = (value instanceof Array && value.length >= 3) ? value : fallback;
    return [RGVFX_num(src[0], 1), RGVFX_num(src[1], 1), RGVFX_num(src[2], 1), 1];
}

// ---------------------------------------------------------------------------
// Recipe lifecycle
// ---------------------------------------------------------------------------

// Validate CFG and open the undo group. Throws (the recipe's catch records
// it) when the recipe was not rendered through render_jsx.py.
function RGVFX_begin(recipe, cfg, required) {
    var missing = [];
    var i;
    RGVFX_report.info.recipe = recipe;
    if (!cfg) {
        throw new Error("cfg_missing: CFG is null; render this recipe with render_jsx.py");
    }
    for (i = 0; i < required.length; i++) {
        if (typeof cfg[required[i]] == "undefined" || cfg[required[i]] === null) {
            missing.push(required[i]);
        }
    }
    if (missing.length > 0) {
        throw new Error("cfg_missing: " + missing.join(", "));
    }
    RGVFX_report.info.effect_id = cfg.effect_id;
    app.beginUndoGroup("RGVFX: " + recipe);
    RGVFX_undoOpen = true;
}

function RGVFX_fail(err) {
    var text = String(err);
    if (err && typeof err.line == "number") {
        text += " (line " + err.line + ")";
    }
    RGVFX_report.errors.push(text);
}

// Write the report next to the handoff files (hand-off mode, where nobody
// reads the script's return value). Needs the AE preference "Allow Scripts
// to Write Files and Access Network"; failure is only a warning.
function RGVFX_writeReport(path) {
    var file;
    try {
        file = new File(path);
        file.encoding = "UTF-8";
        if (!file.open("w")) {
            RGVFX_warn("report_not_written:" + path);
            return false;
        }
        file.write(RGVFX_json(RGVFX_report));
        file.close();
        return true;
    } catch (err) {
        RGVFX_warn("report_not_written:" + path);
        return false;
    }
}

// Close the undo group opened by RGVFX_begin (safe to call twice).
function RGVFX_closeUndo() {
    try {
        if (RGVFX_undoOpen) {
            RGVFX_undoOpen = false;
            app.endUndoGroup();
        }
    } catch (err) {
        RGVFX_warn("undo_group_not_closed");
    }
}

// Close the undo group and, when CFG.report_path is set, write the report.
// Called from the recipe's finally block; never throws.
function RGVFX_end(cfg) {
    RGVFX_closeUndo();
    if (cfg && typeof cfg.report_path == "string" && cfg.report_path != "") {
        RGVFX_writeReport(cfg.report_path);
    }
}

// ---------------------------------------------------------------------------
// Comps and layers
// ---------------------------------------------------------------------------

function RGVFX_findComp(name) {
    var i, item;
    for (i = 1; i <= app.project.numItems; i++) {
        item = app.project.item(i);
        if (item instanceof CompItem && item.name == name) {
            return item;
        }
    }
    return null;
}

// Find the comp by name or create it; an existing comp is resized/retimed.
function RGVFX_findOrCreateComp(name, w, h, durSec, fps) {
    var comp = RGVFX_findComp(name);
    if (comp) {
        comp.width = w;
        comp.height = h;
        comp.pixelAspect = 1;
        comp.frameRate = fps;
        comp.duration = durSec;
        RGVFX_mark(false, "comp:" + name);
        return comp;
    }
    // addComp(name, width, height, pixelAspect, duration (s), frameRate)
    comp = app.project.items.addComp(name, w, h, 1, durSec, fps);
    RGVFX_mark(true, "comp:" + name);
    return comp;
}

// The layer whose comment equals the tag, or null.
function RGVFX_findLayer(comp, tag) {
    var i, layer;
    for (i = 1; i <= comp.numLayers; i++) {
        layer = comp.layer(i);
        if (layer.comment == tag) {
            return layer;
        }
    }
    return null;
}

function RGVFX_tagLayer(layer, tag) {
    layer.comment = tag;
}

// Make the layer cover [0, durSec] of its comp.
function RGVFX_span(layer, durSec) {
    try {
        layer.startTime = 0;
        layer.inPoint = 0;
        layer.outPoint = durSec;
    } catch (err) {
        RGVFX_warn("layer_span_not_set:" + layer.comment);
    }
}

// ---------------------------------------------------------------------------
// Properties, effects, keyframes
// ---------------------------------------------------------------------------

// Child of a property group by matchName, or null (with a warning).
function RGVFX_prop(group, matchName) {
    var prop = null;
    if (!group) {
        return null;
    }
    try {
        prop = group.property(matchName);
    } catch (err) {
        prop = null;
    }
    if (!prop) {
        RGVFX_warn("property_missing:" + matchName);
        return null;
    }
    return prop;
}

// Find-or-create a named child of an indexed group (shape contents). Always
// call this again instead of keeping a reference: adding a property to an
// indexed group invalidates references to its other children.
function RGVFX_child(group, name, matchName) {
    var i, prop;
    if (!group) {
        return null;
    }
    for (i = 1; i <= group.numProperties; i++) {
        prop = group.property(i);
        if (prop.name == name && prop.matchName == matchName) {
            return prop;
        }
    }
    if (!group.canAddProperty(matchName)) {
        RGVFX_warn("cannot_add:" + matchName);
        return null;
    }
    prop = group.addProperty(matchName);
    prop.name = name;
    return prop;
}

// Find-or-create an effect by matchName. Returns null and records the
// matchName in report.missing_effects when this AE install cannot add it.
// `name` (optional) lets a layer hold several effects of one kind; without it
// the first effect with that matchName is reused.
// The returned reference is only valid until the next RGVFX_addEffect call on
// the same layer, so configure each effect right after adding it.
function RGVFX_addEffect(layer, matchName, name) {
    var parade = layer.property("ADBE Effect Parade");
    var i, fx;
    if (!parade) {
        RGVFX_pushUnique(RGVFX_report.missing_effects, matchName);
        return null;
    }
    for (i = 1; i <= parade.numProperties; i++) {
        fx = parade.property(i);
        if (fx.matchName == matchName && (!name || fx.name == name)) {
            return fx;
        }
    }
    if (!parade.canAddProperty(matchName)) {
        RGVFX_pushUnique(RGVFX_report.missing_effects, matchName);
        return null;
    }
    fx = parade.addProperty(matchName);
    if (name) {
        fx.name = name;
    }
    return fx;
}

// Pad a 2-value array to the property's own dimension count (2D layers
// report 3 values for Position/Scale/Anchor Point).
function RGVFX_fit(prop, value) {
    var current, out, i;
    if (!(value instanceof Array)) {
        return value;
    }
    try {
        current = prop.value;
    } catch (err) {
        return value;
    }
    if (!(current instanceof Array) || current.length <= value.length) {
        return value;
    }
    out = [];
    for (i = 0; i < current.length; i++) {
        out[i] = i < value.length ? value[i] : current[i];
    }
    return out;
}

function RGVFX_clearKeys(prop) {
    while (prop.numKeys > 0) {
        prop.removeKey(1);
    }
}

// Set a static value on a property object (removes old keyframes first).
function RGVFX_setValue(prop, value, label) {
    if (!prop) {
        return false;
    }
    try {
        RGVFX_clearKeys(prop);
        prop.setValue(RGVFX_fit(prop, value));
        return true;
    } catch (err) {
        RGVFX_warn("set_failed:" + label);
        return false;
    }
}

// Set a static value on the child `matchName` of `group`.
function RGVFX_set(group, matchName, value) {
    return RGVFX_setValue(RGVFX_prop(group, matchName), value, matchName);
}

// Set a slider to a fraction (0-1) of its own maximum. Used where the script
// range of a parameter differs from what the UI shows (Glow Threshold).
function RGVFX_setFraction(group, matchName, fraction) {
    var prop = RGVFX_prop(group, matchName);
    if (!prop) {
        return false;
    }
    try {
        if (!prop.hasMax) {
            RGVFX_warn("no_max_value:" + matchName);
            return false;
        }
    } catch (err) {
        RGVFX_warn("no_max_value:" + matchName);
        return false;
    }
    return RGVFX_setValue(prop, fraction * prop.maxValue, matchName);
}

// Replace all keyframes of `prop` with keys = [[timeSec, value], ...].
function RGVFX_setKeys(prop, keys, label) {
    var i;
    if (!prop) {
        return false;
    }
    try {
        RGVFX_clearKeys(prop);
        if (keys.length == 1) {
            prop.setValue(RGVFX_fit(prop, keys[0][1]));
            return true;
        }
        for (i = 0; i < keys.length; i++) {
            prop.setValueAtTime(keys[i][0], RGVFX_fit(prop, keys[i][1]));
        }
        return true;
    } catch (err) {
        RGVFX_warn("keys_failed:" + label);
        return false;
    }
}

function RGVFX_lerp(a, b, u) {
    var out, i;
    if (a instanceof Array) {
        out = [];
        for (i = 0; i < a.length; i++) {
            out[i] = a[i] + (b[i] - a[i]) * u;
        }
        return out;
    }
    return a + (b - a) * u;
}

// Append one key per frame from frame f0 to f1, easing out from v0 to v1
// (fast start, slow end). Baked keys avoid the KeyframeEase API, whose
// argument shape depends on the property type. A key at an existing time
// replaces the earlier one when the keys are applied.
function RGVFX_ramp(keys, f0, f1, v0, v1, fps) {
    var f, u;
    if (f1 <= f0) {
        keys.push([f0 / fps, v1]);
        return keys;
    }
    for (f = f0; f <= f1; f++) {
        u = (f - f0) / (f1 - f0);
        u = 1 - (1 - u) * (1 - u) * (1 - u);
        keys.push([f / fps, RGVFX_lerp(v0, v1, u)]);
    }
    return keys;
}

// Stepped (anime) timing: hold the property's value on a lower frame rate.
// stepFps <= 0 removes the expression.
function RGVFX_stepped(prop, stepFps, label) {
    if (!prop) {
        return false;
    }
    try {
        if (!prop.canSetExpression) {
            RGVFX_warn("expression_not_allowed:" + label);
            return false;
        }
        prop.expression = stepFps > 0 ? "posterizeTime(" + stepFps + ");\nvalue;" : "";
        return true;
    } catch (err) {
        RGVFX_warn("expression_failed:" + label);
        return false;
    }
}

// Put `expression` on `prop`. Missing or locked properties give a warning.
function RGVFX_expr(prop, expression, label) {
    if (!prop) {
        return false;
    }
    try {
        if (!prop.canSetExpression) {
            RGVFX_warn("expression_not_allowed:" + label);
            return false;
        }
        prop.expression = expression;
        return true;
    } catch (err) {
        RGVFX_warn("expression_failed:" + label);
        return false;
    }
}

// Two-pass Glow stack (tight hot core + wide bloom) on `layer`. Radii are
// authored for a 512 px cell and scale with cellPx. Returns the number of
// passes in place; 0 when Glow ("ADBE Glo2") is not available.
function RGVFX_glowStack(layer, cellPx) {
    var k = cellPx / 512;
    // [name, radius px @512, intensity, threshold as a fraction of its range]
    var passes = [
        ["RGVFX glow tight", 10, 1.5, 0.6],
        ["RGVFX glow wide", 60, 0.6, 0.3]
    ];
    var done = 0;
    var i, fx;
    for (i = 0; i < passes.length; i++) {
        fx = RGVFX_addEffect(layer, "ADBE Glo2", passes[i][0]);
        if (!fx) {
            break;
        }
        RGVFX_setFraction(fx, "ADBE Glo2-0002", passes[i][3]);  // Glow Threshold
        RGVFX_set(fx, "ADBE Glo2-0003", passes[i][1] * k);       // Glow Radius
        RGVFX_set(fx, "ADBE Glo2-0004", passes[i][2]);           // Glow Intensity
        done++;
    }
    RGVFX_report.info.glow_passes = done;
    return done;
}
