var CFG = /*@CFG@*/null;
// RGVFX recipe: cel_finish. Render with render_jsx.py (prepends rgvfx_lib.jsx
// and fills CFG); do not run this file on its own.
//
// The After Effects stage of the Blender -> After Effects -> Roblox chain for
// hand-drawn looks. Imports the PNG sequence in CFG.frames_dir (a Blender
// flipbook render), places it in comp RGVFX_<effect_id>_cel and gives it the
// finish of drawn effects animation:
//   - line boil: Turbulent Displace whose evolution jumps on every drawing
//   - broken edges: Roughen Edges with the same stepped evolution
//   - drawings held: Posterize Time at step_fps (12 = "on twos" at 24,
//     15 = on twos at 30)
//   - optional glow stack on top (glow: true), for additive sprites
//
// CFG: effect_id, frames_dir, cell_px, frames (required); fps (30),
// step_fps (15), boil (0-1, default 0.35), rough (0-1, default 0.25),
// glow (false), alpha ("straight" or "premultiplied"), report_path.
(function () {
    app.beginSuppressDialogs();
    try {
        RGVFX_begin("cel_finish", CFG, ["effect_id", "frames_dir", "cell_px", "frames"]);

        var TAG = "RGVFX:" + CFG.effect_id + ":";
        var BASE = "RGVFX_" + CFG.effect_id + "_";
        var size = CFG.cell_px;
        var frames = CFG.frames;
        var fps = RGVFX_num(CFG.fps, 30);
        var dur = frames / fps;
        var i, item, isNew;

        // ---- first PNG of the sequence, by name ---------------------------
        var folder = new Folder(CFG.frames_dir);
        var found = folder.exists ? folder.getFiles("*.png") : [];
        var files = [];
        for (i = 0; found && i < found.length; i++) {
            if (found[i] instanceof File) {
                files.push(found[i]);
            }
        }
        if (files.length == 0) {
            throw new Error("frames_missing: no PNG files in " + CFG.frames_dir);
        }
        files.sort(function (a, b) {
            return a.name < b.name ? -1 : (a.name > b.name ? 1 : 0);
        });
        var first = files[0];

        // ---- footage: find by comment tag, else import --------------------
        var footage = null;
        for (i = 1; i <= app.project.numItems; i++) {
            item = app.project.item(i);
            if (item instanceof FootageItem && item.comment == TAG + "frames") {
                footage = item;
                break;
            }
        }
        isNew = false;
        if (footage) {
            // Re-point at the (possibly re-rendered) sequence.
            footage.replaceWithSequence(first, false);
        } else {
            var io = new ImportOptions(first);
            if (io.canImportAs(ImportAsType.FOOTAGE)) {
                io.importAs = ImportAsType.FOOTAGE;
            }
            io.sequence = true;
            io.forceAlphabetical = false;
            footage = app.project.importFile(io);
            footage.comment = TAG + "frames";
            isNew = true;
        }
        RGVFX_mark(isNew, "footage:" + TAG + "frames");
        footage.name = BASE + "frames";
        try {
            footage.mainSource.conformFrameRate = fps;
        } catch (errFps) {
            RGVFX_warn("conform_frame_rate_not_set");
        }
        try {
            if (footage.mainSource.hasAlpha) {
                footage.mainSource.alphaMode = (CFG.alpha == "premultiplied") ?
                    AlphaMode.PREMULTIPLIED : AlphaMode.STRAIGHT;
            }
        } catch (errAlpha) {
            RGVFX_warn("alpha_mode_not_set");
        }
        var got = Math.round(footage.duration * footage.frameRate);
        if (got != frames) {
            RGVFX_warn("frame_count_mismatch:expected " + frames + ", sequence has " + got);
        }

        // ---- comp + graded layer -------------------------------------------
        var comp = RGVFX_findOrCreateComp(BASE + "cel", size, size, dur, fps);
        comp.bgColor = [0, 0, 0];

        var layer = RGVFX_findLayer(comp, TAG + "cel");
        isNew = false;
        if (!layer) {
            layer = comp.layers.add(footage);
            RGVFX_tagLayer(layer, TAG + "cel");
            isNew = true;
        } else if (!layer.source || layer.source.id != footage.id) {
            layer.replaceSource(footage, false);
        }
        RGVFX_mark(isNew, "layer:" + TAG + "cel");
        layer.name = BASE + "cel";
        RGVFX_span(layer, dur);

        var xf = layer.property("ADBE Transform Group");
        RGVFX_set(xf, "ADBE Position", [size / 2, size / 2]);
        if (footage.width > 0 && footage.height > 0) {
            RGVFX_set(xf, "ADBE Scale",
                [100 * size / footage.width, 100 * size / footage.height]);
            if (footage.width != footage.height) {
                RGVFX_warn("frames_not_square:" + footage.width + "x" + footage.height);
            }
        }

        var k = size / 512;
        var stepFps = RGVFX_num(CFG.step_fps, 15);
        var boil = Math.max(0, Math.min(1, RGVFX_num(CFG.boil, 0.35)));
        var rough = Math.max(0, Math.min(1, RGVFX_num(CFG.rough, 0.25)));
        // A new random shape on every held drawing, the same one while it is held.
        var boilExpr = "Math.floor(time * " + stepFps + ") * 97;";
        var fx, evo;

        if (boil > 0) {
            fx = RGVFX_addEffect(layer, "ADBE Turbulent Displace", "RGVFX line boil");
            if (fx) {
                RGVFX_set(fx, "ADBE Turbulent Displace-0002", 4 + 26 * boil);        // Amount
                RGVFX_set(fx, "ADBE Turbulent Displace-0003", (20 + 50 * boil) * k);  // Size
                evo = RGVFX_prop(fx, "ADBE Turbulent Displace-0006");                 // Evolution
                RGVFX_expr(evo, boilExpr, "boil_evolution");
            }
        }
        if (rough > 0) {
            fx = RGVFX_addEffect(layer, "ADBE Roughen Edges", "RGVFX rough edge");
            if (fx) {
                RGVFX_set(fx, "ADBE Roughen Edges-0002", (2 + 10 * rough) * k);       // Border
                evo = RGVFX_prop(fx, "ADBE Roughen Edges-0009");                      // Evolution (-0011 is the Evolution Options group)
                RGVFX_expr(evo, boilExpr, "rough_evolution");
            }
        }
        fx = RGVFX_addEffect(layer, "ADBE Posterize Time", "RGVFX held drawings");
        if (fx) {
            RGVFX_set(fx, "ADBE Posterize Time-0001", stepFps);                       // Frame Rate
        }
        if (CFG.glow) {
            RGVFX_glowStack(layer, size);
        }
        RGVFX_note("cel_finish_untuned: amounts are starting values; check one frame " +
            "and adjust boil / rough before packing the sheet");

        RGVFX_report.info.step_fps = stepFps;
        RGVFX_report.info.boil = boil;
        RGVFX_report.info.rough = rough;
        RGVFX_report.info.comp = comp.name;
        RGVFX_report.info.size = [comp.width, comp.height];
        RGVFX_report.info.frames = frames;
        RGVFX_report.info.fps = fps;
        RGVFX_report.info.sequence_frames = got;
        RGVFX_report.info.first_file = first.fsName;
        RGVFX_report.info.footage_size = [footage.width, footage.height];
    } catch (err) {
        RGVFX_fail(err);
    } finally {
        RGVFX_end(CFG);
        app.endSuppressDialogs(false);
    }
    return RGVFX_json(RGVFX_report);
})();
