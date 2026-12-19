var CFG = /*@CFG@*/null;
// RGVFX recipe: sheet_comp. Render with render_jsx.py (prepends rgvfx_lib.jsx
// and fills CFG); do not run this file on its own.
//
// Builds comp RGVFX_<effect_id>_sheet (grid * cell_px square, one frame
// long). Cell i holds a copy of CFG.source_comp shifted by -i / fps seconds,
// so frame 0 of the sheet comp shows source frame i in cell i. Cells run
// row-major from the top-left. The comp is then queued in the render queue
// as a single frame.
//
// CFG: effect_id, source_comp, grid, cell_px, frames, out_path (required);
// fps (30), om_template ("RGVFX PNG RGBA Straight"), render (false: queue
// only), report_path.
(function () {
    app.beginSuppressDialogs();
    try {
        RGVFX_begin("sheet_comp", CFG,
            ["effect_id", "source_comp", "grid", "cell_px", "frames", "out_path"]);

        var TAG = "RGVFX:" + CFG.effect_id + ":";
        var BASE = "RGVFX_" + CFG.effect_id + "_";
        var CELL = TAG + "cell_";
        var grid = CFG.grid;
        var cell = CFG.cell_px;
        var frames = CFG.frames;
        var fps = RGVFX_num(CFG.fps, 30);
        var sheetPx = grid * cell;
        var template = (typeof CFG.om_template == "string" && CFG.om_template != "") ?
            CFG.om_template : "RGVFX PNG RGBA Straight";
        var i, isNew, layer, xf, tag, n;

        var source = RGVFX_findComp(CFG.source_comp);
        if (!source) {
            throw new Error("source_comp_missing: no comp named " + CFG.source_comp);
        }
        if (source.name == BASE + "sheet") {
            throw new Error("source_comp_invalid: the sheet comp cannot be its own source");
        }

        var count = Math.min(frames, grid * grid);
        if (frames > grid * grid) {
            RGVFX_warn("frames_exceed_grid:" + frames + " frames, " + (grid * grid) + " cells");
        }
        if (sheetPx > 1024) {
            RGVFX_warn("sheet_over_1024:" + sheetPx + " px (Roblox downscales it)");
        }
        if (Math.round(source.duration * fps) < count) {
            RGVFX_warn("source_too_short:" + CFG.source_comp + " has fewer than " +
                count + " frames");
        }

        var comp = RGVFX_findOrCreateComp(BASE + "sheet", sheetPx, sheetPx, 1 / fps, fps);
        comp.bgColor = [0, 0, 0];

        // ---- cells ---------------------------------------------------------
        for (i = 0; i < count; i++) {
            tag = CELL + i;
            layer = RGVFX_findLayer(comp, tag);
            isNew = false;
            if (!layer) {
                layer = comp.layers.add(source);
                RGVFX_tagLayer(layer, tag);
                isNew = true;
            } else if (!layer.source || layer.source.id != source.id) {
                layer.replaceSource(source, false);
            }
            RGVFX_mark(isNew, "layer:" + tag);
            layer.name = BASE + "cell_" + i;
            try {
                layer.startTime = -i / fps;
                layer.inPoint = -i / fps;
                layer.outPoint = -i / fps + source.duration;
            } catch (errTime) {
                RGVFX_warn("cell_time_not_set:" + i);
            }
            try {
                layer.samplingQuality = LayerSamplingQuality.BICUBIC;
            } catch (errSampling) {
                RGVFX_note("bicubic_sampling_not_set");
            }
            xf = layer.property("ADBE Transform Group");
            RGVFX_set(xf, "ADBE Anchor Point", [source.width / 2, source.height / 2]);
            RGVFX_set(xf, "ADBE Position",
                [(i % grid + 0.5) * cell, (Math.floor(i / grid) + 0.5) * cell]);
            RGVFX_set(xf, "ADBE Scale",
                [100 * cell / source.width, 100 * cell / source.height]);
        }

        // Drop cells left over from an earlier run with more frames.
        var surplus = [];
        for (i = 1; i <= comp.numLayers; i++) {
            layer = comp.layer(i);
            tag = String(layer.comment);
            if (tag.substring(0, CELL.length) == CELL) {
                n = parseInt(tag.substring(CELL.length), 10);
                if (isNaN(n) || n >= count) {
                    surplus.push(layer);
                }
            }
        }
        for (i = 0; i < surplus.length; i++) {
            surplus[i].remove();
        }
        if (surplus.length > 0) {
            RGVFX_note("removed_surplus_cells:" + surplus.length);
        }

        // ---- render queue: one item for this comp, never two ---------------
        var rq = app.project.renderQueue;
        var rqi = null;
        var stale = [];
        var entry;
        for (i = 1; i <= rq.numItems; i++) {
            entry = rq.item(i);
            if (entry.comp.id != comp.id) {
                continue;
            }
            if (!rqi && (entry.status == RQItemStatus.QUEUED ||
                    entry.status == RQItemStatus.UNQUEUED ||
                    entry.status == RQItemStatus.NEEDS_OUTPUT)) {
                rqi = entry;
            } else {
                stale.push(entry);  // finished, stopped or duplicate
            }
        }
        isNew = false;
        for (i = 0; i < stale.length; i++) {
            try {
                stale[i].remove();
            } catch (errStale) {
                RGVFX_warn("render_queue_item_not_removed");
            }
        }
        if (!rqi) {
            rqi = app.project.renderQueue.items.add(comp);
            isNew = stale.length == 0;
        }
        RGVFX_mark(isNew, "render_queue:" + comp.name);

        try {
            if (RGVFX_has(rqi.templates, "Best Settings")) {
                rqi.applyTemplate("Best Settings");
            } else {
                RGVFX_note("render_settings_template_missing:Best Settings");
            }
        } catch (errSettings) {
            RGVFX_note("render_settings_template_missing:Best Settings");
        }
        try {
            rqi.timeSpanStart = 0;
            rqi.timeSpanDuration = comp.frameDuration;
        } catch (errSpan) {
            RGVFX_warn("render_time_span_not_set");
        }

        var ready = false;
        var om = rqi.outputModule(1);
        if (!RGVFX_has(om.templates, template)) {
            // The format (PNG, RGB+Alpha, straight) can only come from a
            // template. Without it the output would be wrong: do not render.
            RGVFX_warn("om_template_missing:" + template);
            try {
                rqi.render = false;
            } catch (errOff) {
                RGVFX_note("render_flag_not_cleared");
            }
        } else {
            om.applyTemplate(template);
            var outFile = new File(CFG.out_path);
            try {
                if (outFile.parent && !outFile.parent.exists) {
                    outFile.parent.create();
                }
            } catch (errDir) {
                RGVFX_warn("out_dir_not_created:" + CFG.out_path);
            }
            om = rqi.outputModule(1);  // fresh reference after applyTemplate
            om.file = outFile;
            try {
                rqi.render = true;
            } catch (errOn) {
                RGVFX_warn("render_flag_not_set");
            }
            ready = true;
            RGVFX_note("single_frame_name: AE may add a frame number to the file " +
                "name; use [#####] in out_path and look for frame 00000");
        }

        var rendered = false;
        if (CFG.render === true && ready) {
            // Starting the queue renders everything queued, so only do it
            // when this item is the only one waiting.
            var others = 0;
            for (i = 1; i <= rq.numItems; i++) {
                entry = rq.item(i);
                if (entry.comp.id != comp.id && entry.status == RQItemStatus.QUEUED) {
                    others++;
                }
            }
            if (others > 0) {
                RGVFX_warn("render_skipped:" + others + " other item(s) queued");
            } else {
                RGVFX_closeUndo();  // do not render inside an open undo group
                app.project.renderQueue.render();
                rendered = true;
            }
        }

        RGVFX_report.info.comp = comp.name;
        RGVFX_report.info.size = [comp.width, comp.height];
        RGVFX_report.info.grid = grid;
        RGVFX_report.info.cells = count;
        RGVFX_report.info.source_comp = source.name;
        RGVFX_report.info.om_template = template;
        RGVFX_report.info.out_path = CFG.out_path;
        RGVFX_report.info.queued = ready;
        RGVFX_report.info.rendered = rendered;
    } catch (err) {
        RGVFX_fail(err);
    } finally {
        RGVFX_end(CFG);
        app.endSuppressDialogs(false);
    }
    return RGVFX_json(RGVFX_report);
})();
