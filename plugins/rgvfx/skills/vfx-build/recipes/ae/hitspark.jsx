var CFG = /*@CFG@*/null;
// RGVFX recipe: hitspark. Render with render_jsx.py (prepends rgvfx_lib.jsx
// and fills CFG); do not run this file on its own.
//
// Builds comp RGVFX_<effect_id>_hitspark (cell_px square, frames / fps long):
//   star     shape layer, 4-point star that pops and shrinks
//   streaks  shape layer, radial burst of thin streaks flying outward
//   glow     adjustment layer with a two-pass Glow stack
// Animation is baked ease-out keys held on `step_fps` (posterizeTime).
//
// CFG: effect_id, cell_px, frames (required); fps (30), step_fps (15, 0 =
// smooth), streaks (8), color ([r, g, b] 0-1, default white so the engine can
// tint it), report_path.
(function () {
    app.beginSuppressDialogs();
    try {
        RGVFX_begin("hitspark", CFG, ["effect_id", "cell_px", "frames"]);

        var TAG = "RGVFX:" + CFG.effect_id + ":";
        var BASE = "RGVFX_" + CFG.effect_id + "_";
        var size = CFG.cell_px;
        var frames = CFG.frames;
        var fps = RGVFX_num(CFG.fps, 30);
        var stepFps = RGVFX_num(CFG.step_fps, 15);
        var count = Math.max(3, Math.round(RGVFX_num(CFG.streaks, 8)));
        var color = RGVFX_color(CFG.color, [1, 1, 1]);
        var dur = frames / fps;
        var center = [size / 2, size / 2];
        var isNew, group, item, xf, keys;

        if (stepFps >= fps) {
            stepFps = 0;
        }

        // Beats, in frames. The peak is the impact: within the first 25%.
        var peakF = Math.max(1, Math.round(frames * 0.15));
        if (peakF > frames - 1) {
            peakF = Math.max(0, frames - 1);
        }
        var holdF = peakF + 2;
        var endF = Math.max(holdF + 1, frames - 2);
        if (peakF > frames * 0.25) {
            RGVFX_warn("too_few_frames:impact at frame " + peakF + " of " + frames);
        }

        var comp = RGVFX_findOrCreateComp(BASE + "hitspark", size, size, dur, fps);
        comp.bgColor = [0, 0, 0];

        // Fresh reference to the contents of a named shape group.
        // (A function expression: ES3 has no function declarations in blocks.)
        var contents = function (layer, groupName) {
            var root = layer.property("ADBE Root Vectors Group");
            var grp = RGVFX_child(root, groupName, "ADBE Vector Group");
            return grp ? grp.property("ADBE Vectors Group") : null;
        };

        // ---- star -------------------------------------------------------
        var star = RGVFX_findLayer(comp, TAG + "star");
        isNew = false;
        if (!star) {
            star = comp.layers.addShape();
            RGVFX_tagLayer(star, TAG + "star");
            isNew = true;
        }
        RGVFX_mark(isNew, "layer:" + TAG + "star");
        star.name = BASE + "star";
        RGVFX_span(star, dur);

        // Add every item first, then look each one up again to configure it.
        group = contents(star, "star");
        RGVFX_child(group, "path", "ADBE Vector Shape - Star");
        group = contents(star, "star");
        RGVFX_child(group, "fill", "ADBE Vector Graphic - Fill");

        var outer = size * 0.30;  // 115% pop + wide glow stay inside the cell
        group = contents(star, "star");
        item = RGVFX_child(group, "path", "ADBE Vector Shape - Star");
        if (item) {
            RGVFX_set(item, "ADBE Vector Star Type", 1);  // 1 = star, 2 = polygon
            RGVFX_set(item, "ADBE Vector Star Points", 4);
            RGVFX_set(item, "ADBE Vector Star Position", [0, 0]);
            RGVFX_set(item, "ADBE Vector Star Rotation", 0);
            RGVFX_set(item, "ADBE Vector Star Outer Radius", outer);
            RGVFX_set(item, "ADBE Vector Star Inner Radius", outer * 0.14);
        }
        group = contents(star, "star");
        item = RGVFX_child(group, "fill", "ADBE Vector Graphic - Fill");
        if (item) {
            RGVFX_set(item, "ADBE Vector Fill Color", color);
        }

        xf = star.property("ADBE Transform Group");
        RGVFX_set(xf, "ADBE Anchor Point", [0, 0]);
        RGVFX_set(xf, "ADBE Position", center);

        keys = RGVFX_ramp([], 0, peakF, [30, 30], [115, 115], fps);
        RGVFX_ramp(keys, peakF, holdF, [115, 115], [100, 100], fps);
        RGVFX_ramp(keys, holdF, endF, [100, 100], [0, 0], fps);
        item = RGVFX_prop(xf, "ADBE Scale");
        RGVFX_setKeys(item, keys, "star scale");
        RGVFX_stepped(item, stepFps, "star scale");

        item = RGVFX_prop(xf, "ADBE Rotate Z");
        RGVFX_setKeys(item, RGVFX_ramp([], 0, endF, 0, 25, fps), "star rotation");
        RGVFX_stepped(item, stepFps, "star rotation");

        keys = RGVFX_ramp([[0, 100]], holdF, endF, 100, 0, fps);
        item = RGVFX_prop(xf, "ADBE Opacity");
        RGVFX_setKeys(item, keys, "star opacity");
        RGVFX_stepped(item, stepFps, "star opacity");

        // ---- streaks ----------------------------------------------------
        var streaks = RGVFX_findLayer(comp, TAG + "streaks");
        isNew = false;
        if (!streaks) {
            streaks = comp.layers.addShape();
            RGVFX_tagLayer(streaks, TAG + "streaks");
            isNew = true;
        }
        RGVFX_mark(isNew, "layer:" + TAG + "streaks");
        streaks.name = BASE + "streaks";
        RGVFX_span(streaks, dur);
        try {
            streaks.blendingMode = BlendingMode.ADD;
        } catch (errBlend) {
            RGVFX_warn("blend_mode_not_set:streaks");
        }

        // One streak + fill, repeated around the layer origin.
        group = contents(streaks, "burst");
        RGVFX_child(group, "streak", "ADBE Vector Shape - Rect");
        group = contents(streaks, "burst");
        RGVFX_child(group, "fill", "ADBE Vector Graphic - Fill");
        group = contents(streaks, "burst");
        RGVFX_child(group, "repeat", "ADBE Vector Filter - Repeater");

        var thick = Math.max(1.5, size * 0.014);
        group = contents(streaks, "burst");
        item = RGVFX_child(group, "streak", "ADBE Vector Shape - Rect");
        if (item) {
            // Distance from the center: fast out, then settle.
            keys = RGVFX_ramp([], 0, endF, [0, -size * 0.10], [0, -size * 0.34], fps);
            xf = RGVFX_prop(item, "ADBE Vector Rect Position");
            RGVFX_setKeys(xf, keys, "streak position");
            RGVFX_stepped(xf, stepFps, "streak position");
            // Length: stretch on impact, then burn away to nothing.
            keys = RGVFX_ramp([], 0, peakF, [thick, size * 0.04], [thick, size * 0.20], fps);
            RGVFX_ramp(keys, peakF, endF, [thick, size * 0.20], [thick, 0], fps);
            xf = RGVFX_prop(item, "ADBE Vector Rect Size");
            RGVFX_setKeys(xf, keys, "streak size");
            RGVFX_stepped(xf, stepFps, "streak size");
        }
        group = contents(streaks, "burst");
        item = RGVFX_child(group, "fill", "ADBE Vector Graphic - Fill");
        if (item) {
            RGVFX_set(item, "ADBE Vector Fill Color", color);
        }
        group = contents(streaks, "burst");
        item = RGVFX_child(group, "repeat", "ADBE Vector Filter - Repeater");
        if (item) {
            RGVFX_set(item, "ADBE Vector Repeater Copies", count);
            xf = RGVFX_prop(item, "ADBE Vector Repeater Transform");
            RGVFX_set(xf, "ADBE Vector Repeater Anchor", [0, 0]);
            RGVFX_set(xf, "ADBE Vector Repeater Position", [0, 0]);  // default is [100, 0]
            RGVFX_set(xf, "ADBE Vector Repeater Rotation", 360 / count);
        }

        xf = streaks.property("ADBE Transform Group");
        RGVFX_set(xf, "ADBE Anchor Point", [0, 0]);
        RGVFX_set(xf, "ADBE Position", center);
        RGVFX_set(xf, "ADBE Scale", [100, 100]);
        RGVFX_set(xf, "ADBE Rotate Z", 180 / count);  // sit between star points
        keys = RGVFX_ramp([[0, 100]], holdF, endF, 100, 0, fps);
        item = RGVFX_prop(xf, "ADBE Opacity");
        RGVFX_setKeys(item, keys, "streaks opacity");
        RGVFX_stepped(item, stepFps, "streaks opacity");

        // ---- glow (adjustment layer on top) -------------------------------
        var glow = RGVFX_findLayer(comp, TAG + "glow");
        isNew = false;
        if (!glow) {
            // addSolid(color, name, width, height, pixelAspect, duration)
            glow = comp.layers.addSolid([0, 0, 0], BASE + "glow", size, size, 1, dur);
            RGVFX_tagLayer(glow, TAG + "glow");
            isNew = true;
        }
        RGVFX_mark(isNew, "layer:" + TAG + "glow");
        glow.name = BASE + "glow";
        glow.adjustmentLayer = true;
        RGVFX_span(glow, dur);
        xf = glow.property("ADBE Transform Group");
        RGVFX_set(xf, "ADBE Position", center);
        if (glow.source && glow.source.width > 0 && glow.source.height > 0) {
            // The solid keeps its first size; cover the comp after a resize.
            RGVFX_set(xf, "ADBE Scale",
                [100 * size / glow.source.width, 100 * size / glow.source.height]);
        }
        RGVFX_glowStack(glow, size);

        RGVFX_report.info.comp = comp.name;
        RGVFX_report.info.size = [comp.width, comp.height];
        RGVFX_report.info.frames = frames;
        RGVFX_report.info.fps = fps;
        RGVFX_report.info.step_fps = stepFps;
        RGVFX_report.info.impact_frame = peakF;
        RGVFX_report.info.layers = comp.numLayers;
    } catch (err) {
        RGVFX_fail(err);
    } finally {
        RGVFX_end(CFG);
        app.endSuppressDialogs(false);
    }
    return RGVFX_json(RGVFX_report);
})();
