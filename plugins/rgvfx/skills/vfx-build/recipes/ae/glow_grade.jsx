var CFG = /*@CFG@*/null;
// RGVFX recipe: glow_grade. Render with render_jsx.py (prepends rgvfx_lib.jsx
// and fills CFG); do not run this file on its own.
//
// Imports the PNG sequence in CFG.frames_dir (a Blender flipbook render),
// places it in comp RGVFX_<effect_id>_grade (cell_px square, frames / fps
// long) and applies a two-pass Glow stack plus Curves.
//
// CFG: effect_id, frames_dir, cell_px, frames (required); fps (30), alpha
// ("straight" or "premultiplied", default "straight"), report_path.
(function () {
    app.beginSuppressDialogs();
    try {
        RGVFX_begin("glow_grade", CFG, ["effect_id", "frames_dir", "cell_px", "frames"]);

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
        var comp = RGVFX_findOrCreateComp(BASE + "grade", size, size, dur, fps);
        comp.bgColor = [0, 0, 0];

        var layer = RGVFX_findLayer(comp, TAG + "grade");
        isNew = false;
        if (!layer) {
            layer = comp.layers.add(footage);
            RGVFX_tagLayer(layer, TAG + "grade");
            isNew = true;
        } else if (!layer.source || layer.source.id != footage.id) {
            layer.replaceSource(footage, false);
        }
        RGVFX_mark(isNew, "layer:" + TAG + "grade");
        layer.name = BASE + "grade";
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

        RGVFX_glowStack(layer, size);
        if (RGVFX_addEffect(layer, "ADBE CurvesCustom", "RGVFX curves")) {
            // The curve itself is a custom value that scripts cannot write.
            RGVFX_note("curves_identity: Curves added with a straight curve; " +
                "shape the highlight roll-off by hand if the core clips");
        }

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
