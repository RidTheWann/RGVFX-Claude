"""Task 8: After Effects ExtendScript library, recipes and renderer.

After Effects cannot run here, so the checks are:
  * every .jsx parses as strict ES3 (tests/js/parse_es3.mjs),
  * static shape checks (matchNames only, find-before-create),
  * the rendered scripts are executed twice in Node against a small mock of the
    AE object model (AE_MOCK below) to prove control flow and idempotency.
The mock proves the scripts do not duplicate items and never throw; it does
not prove that After Effects accepts every call.
"""
import json
import re
import subprocess
import sys

import pytest

from conftest import ROOT

BUILD = ROOT / "plugins" / "rgvfx" / "skills" / "vfx-build"
AE_DIR = BUILD / "recipes" / "ae"
SCRIPTS = BUILD / "scripts"
sys.path.insert(0, str(SCRIPTS))

LIB = AE_DIR / "rgvfx_lib.jsx"
RECIPES = ["hitspark", "glow_grade", "cel_finish", "sheet_comp"]
ALL_JSX = ["rgvfx_lib"] + RECIPES
MARKER = "/*@CFG@*/"

CFGS = {
    "hitspark": {"effect_id": "lightning_hitspark_t1", "cell_px": 256, "frames": 16},
    "glow_grade": {
        "effect_id": "fire_slash_t3",
        "frames_dir": "/tmp/rgvfx/fire_slash_t3/blender/frames",
        "cell_px": 256,
        "frames": 16,
    },
    "cel_finish": {
        "effect_id": "lightning_strike",
        "frames_dir": "/tmp/rgvfx/lightning_strike/blender/frames",
        "cell_px": 256,
        "frames": 16,
    },
    "sheet_comp": {
        "effect_id": "fire_slash_t3",
        "source_comp": "RGVFX_fire_slash_t3_grade",
        "grid": 4,
        "cell_px": 256,
        "frames": 16,
        "out_path": "/tmp/rgvfx/fire_slash_t3/ae/renders/sheet_[#####].png",
    },
}
REQUIRED = {
    "hitspark": ["effect_id", "cell_px", "frames"],
    "glow_grade": ["effect_id", "frames_dir", "cell_px", "frames"],
    "cel_finish": ["effect_id", "frames_dir", "cell_px", "frames"],
    "sheet_comp": ["effect_id", "source_comp", "grid", "cell_px", "frames", "out_path"],
}
PNG_FILES = [f"frame_{i:04d}.png" for i in range(1, 17)]
SOURCE_COMP = {"name": "RGVFX_fire_slash_t3_grade", "width": 512, "height": 512,
               "duration": 16 / 30, "frameRate": 30}
MOCK_OPTS = {
    "hitspark": {},
    "glow_grade": {"png_files": PNG_FILES},
    "cel_finish": {"png_files": PNG_FILES},
    "sheet_comp": {"comps": [SOURCE_COMP], "om_templates": ["Lossless", "RGVFX PNG RGBA Straight"]},
}


def jsx_path(name: str):
    return AE_DIR / f"{name}.jsx"


def read(name: str) -> str:
    return jsx_path(name).read_text(encoding="utf-8")


def render(recipe: str, cfg=None) -> str:
    from render_jsx import render_jsx
    return render_jsx(recipe, CFGS[recipe] if cfg is None else cfg)


# --------------------------------------------------------------------------
# Syntax and static shape
# --------------------------------------------------------------------------

@pytest.mark.parametrize("name", ALL_JSX)
def test_lib_and_recipes_parse_es3(node_parse_es3, name):
    res = node_parse_es3(jsx_path(name))
    assert res.returncode == 0, res.stderr


def test_parse_es3_rejects_modern_syntax(node_parse_es3, tmp_path):
    for i, bad in enumerate(["let a = 1;", "var a = () => 1;", "var a = [1, 2,];",
                             "var a = {class: 1};", "var a = `x`;", "#include 'x.jsx'"]):
        f = tmp_path / f"bad{i}.jsx"
        f.write_text(bad, encoding="utf-8")
        assert node_parse_es3(f).returncode != 0, bad


@pytest.mark.parametrize("name", ALL_JSX)
def test_sources_are_ascii(name):
    read(name).encode("ascii")


@pytest.mark.parametrize("name", ALL_JSX)
def test_no_es5_runtime_apis(name):
    """ExtendScript has no JSON object and no ES5 array/string/object extras."""
    src = re.sub(r"(?m)(^|\s)//.*$", "", read(name))  # code only, not comments
    banned = [r"\bJSON\b", r"\.forEach\(", r"\.map\(", r"\.filter\(", r"\.reduce\(",
              r"\.indexOf\(", r"\.lastIndexOf\(", r"\.trim\(", r"\.bind\(", r"\.some\(",
              r"\.every\(", r"\bObject\.keys\b", r"\bObject\.create\b",
              r"\bArray\.isArray\b", r"\bDate\.now\b", r"\bconsole\."]
    for pat in banned:
        assert not re.search(pat, src), f"{name}.jsx uses {pat}"


@pytest.mark.parametrize("recipe", RECIPES)
def test_recipe_wrapper_shape(recipe):
    src = read(recipe)
    assert src.splitlines()[0] == "var CFG = /*@CFG@*/null;"
    assert src.count(MARKER) == 1
    assert "app.beginSuppressDialogs()" in src
    assert "app.endSuppressDialogs(false)" in src
    assert re.search(r"\}\s*finally\s*\{", src)
    assert "return RGVFX_json(RGVFX_report);" in src
    # The IIFE is the last statement, so its value is the script's result.
    assert src.rstrip().endswith("})();")
    assert '"RGVFX:" + ' in src  # layer tags RGVFX:<effect_id>:<role>


def test_lib_interface():
    src = read("rgvfx_lib")
    for fn in ["RGVFX_json", "RGVFX_findOrCreateComp", "RGVFX_findLayer", "RGVFX_tagLayer",
               "RGVFX_addEffect"]:
        assert re.search(rf"function {fn}\(", src), fn
    assert re.search(r"var RGVFX_report\s*=", src)
    for key in ["created", "updated", "missing_effects", "warnings"]:
        assert re.search(rf"\b{key}\s*:\s*\[\]", src), key
    assert MARKER not in src
    assert "canAddProperty" in src
    assert "layer.comment" in src


@pytest.mark.parametrize("recipe", RECIPES)
def test_matchnames_only(recipe):
    """Effects and properties are addressed by matchName, never by display name."""
    src = read(recipe)
    lit = r"""(["'])((?:(?!\1).)*)\1"""
    patterns = [
        r"\b(?:addProperty|canAddProperty)\(\s*" + lit,     # direct adds
        r"RGVFX_addEffect\(\s*[\w.]+\s*,\s*" + lit,          # effects
        r"\.property\(\s*" + lit,                             # lookups
        r"RGVFX_(?:set|setFraction|prop)\(\s*[\w.]+\s*,\s*" + lit,  # effect params
    ]
    seen = 0
    for pat in patterns:
        for m in re.finditer(pat, src):
            seen += 1
            assert m.group(2).startswith(("ADBE ", "CC ")), f"{recipe}: {m.group(0)}"
    # Shape contents: RGVFX_child(group, "<our name>", "<matchName>").
    for m in re.finditer(r"RGVFX_child\([^;]*?,\s*" + lit + r"\s*\)", src):
        seen += 1
        assert m.group(2).startswith("ADBE "), f"{recipe}: {m.group(0)}"
    assert seen, "no matchName call found; the patterns above are stale"
    # Display-name accessors are not allowed.
    assert not re.search(r"\.effect\(", src)
    # Effects only go through RGVFX_addEffect (canAddProperty + report).
    assert not re.search(r"""addProperty\(\s*["']ADBE Effect""", src)
    assert "ADBE Effect Parade" not in src


def test_matchnames_only_in_lib():
    src = read("rgvfx_lib")
    for m in re.finditer(r"""\.property\(\s*(["'])((?:(?!\1).)*)\1""", src):
        assert m.group(2).startswith(("ADBE ", "CC ")), m.group(0)
    assert "ADBE Glo2" in src  # shared glow stack


@pytest.mark.parametrize("recipe", RECIPES)
def test_idempotent_shape(recipe):
    """Review Focus 4: look up before creating, so a re-run never duplicates."""
    src = read(recipe)
    assert "RGVFX_findOrCreateComp(" in src
    assert "addComp(" not in src
    creations = [m.start() for m in re.finditer(
        r"\.layers\.(?:add|addShape|addSolid|addNull|addText|addCamera|addLight)\(", src)]
    assert creations, "recipe creates no layers?"
    finds = [m.start() for m in re.finditer(r"RGVFX_findLayer\(", src)]
    assert len(finds) >= len(creations)
    for pos in creations:
        before = [f for f in finds if f < pos]
        assert before, "layer created before any RGVFX_findLayer lookup"
        # The creation sits in the not-found branch of the nearest lookup.
        assert re.search(r"if\s*\(\s*!\s*\w+\s*\)\s*\{", src[before[-1]:pos])
    assert "RGVFX_tagLayer(" in src


def test_sheet_comp_render_queue_shape():
    src = read("sheet_comp")
    assert '"RGVFX PNG RGBA Straight"' in src
    assert "om_template_missing" in src
    assert "renderQueue.items.add(" in src
    assert src.count("renderQueue.items.add(") == 1


def test_hitspark_uses_stepped_timing_and_glow():
    src = read("hitspark")
    lib = read("rgvfx_lib")
    assert "posterizeTime(" in lib + src
    assert "ADBE Vector Shape - Star" in src
    assert "RGVFX_glowStack(" in src
    assert "ADBE CurvesCustom" in read("glow_grade")


# --------------------------------------------------------------------------
# render_jsx
# --------------------------------------------------------------------------

@pytest.mark.parametrize("recipe", RECIPES)
def test_render_replaces_cfg(recipe, node_parse_es3, tmp_path):
    out = render(recipe)
    assert MARKER not in out
    for fn in ["function RGVFX_json(", "function RGVFX_findOrCreateComp(",
               "function RGVFX_findLayer(", "function RGVFX_addEffect("]:
        assert fn in out
    assert out.index("function RGVFX_json(") < out.index("var CFG = ")
    line = next(l for l in out.splitlines() if l.startswith("var CFG = "))
    assert json.loads(line[len("var CFG = "):-1]) == CFGS[recipe]
    out.encode("ascii")
    f = tmp_path / f"{recipe}.jsx"
    f.write_text(out, encoding="utf-8")
    res = node_parse_es3(f)
    assert res.returncode == 0, res.stderr


def test_render_accepts_recipe_file_name():
    assert render("hitspark") == __import__("render_jsx").render_jsx("hitspark.jsx", CFGS["hitspark"])


def test_render_escapes_strings_for_es3_source(node_parse_es3, tmp_path):
    cfg = dict(CFGS["glow_grade"])
    cfg["frames_dir"] = "C:\\Users\\Rizky \"R\"\\tebasan\u2028api\u2029\u00e9\u706b/*@CFG@*/"
    out = render("glow_grade", cfg)
    out.encode("ascii")
    assert "\u2028" not in out and "\u2029" not in out
    assert "\\u2028" in out and "\\u2029" in out
    f = tmp_path / "g.jsx"
    f.write_text(out, encoding="utf-8")
    assert node_parse_es3(f).returncode == 0
    line = next(l for l in out.splitlines() if l.startswith("var CFG = "))
    assert json.loads(line[len("var CFG = "):-1]) == cfg


def test_missing_cfg_key():
    cfg = dict(CFGS["hitspark"])
    del cfg["cell_px"]
    with pytest.raises(KeyError, match="cell_px"):
        render("hitspark", cfg)


@pytest.mark.parametrize("recipe", RECIPES)
def test_missing_cfg_keys_all_named(recipe):
    with pytest.raises(KeyError) as exc:
        render(recipe, {})
    for key in REQUIRED[recipe]:
        assert key in str(exc.value)
    # A None value counts as missing.
    cfg = dict(CFGS[recipe])
    cfg[REQUIRED[recipe][-1]] = None
    with pytest.raises(KeyError, match=REQUIRED[recipe][-1]):
        render(recipe, cfg)


def test_unknown_recipe_and_bad_values():
    from render_jsx import render_jsx
    with pytest.raises(ValueError, match="unknown recipe"):
        render_jsx("explode", {})
    with pytest.raises(ValueError, match="unknown recipe"):
        render_jsx("../../../etc/passwd", {})
    with pytest.raises(TypeError):
        render_jsx("hitspark", ["not", "a", "dict"])
    for key, bad in [("cell_px", 0), ("frames", -1), ("cell_px", "256"), ("frames", 1.5),
                     ("frames", True), ("effect_id", "bad id"), ("effect_id", "a:b"),
                     ("effect_id", "")]:
        cfg = dict(CFGS["hitspark"])
        cfg[key] = bad
        with pytest.raises(ValueError, match=key):
            render_jsx("hitspark", cfg)
    cfg = dict(CFGS["sheet_comp"], grid=0)
    with pytest.raises(ValueError, match="grid"):
        render_jsx("sheet_comp", cfg)
    cfg = dict(CFGS["hitspark"], fps=0)
    with pytest.raises(ValueError, match="fps"):
        render_jsx("hitspark", cfg)


def test_cli_writes_handoff(tmp_path):
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps(CFGS["hitspark"]), encoding="utf-8")
    out = tmp_path / "handoff" / "ae" / "01_hitspark.jsx"
    res = subprocess.run(
        [sys.executable, str(SCRIPTS / "render_jsx.py"), "hitspark", "--cfg", str(cfg),
         "--out", str(out)], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    assert out.read_text(encoding="ascii") == render("hitspark")
    assert str(out) in res.stdout


def test_cli_reports_missing_key(tmp_path):
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"effect_id": "x", "frames": 8}), encoding="utf-8")
    out = tmp_path / "out.jsx"
    res = subprocess.run(
        [sys.executable, str(SCRIPTS / "render_jsx.py"), "hitspark", "--cfg", str(cfg),
         "--out", str(out)], capture_output=True, text=True)
    assert res.returncode == 2
    assert "cell_px" in res.stderr
    assert not out.exists()


def test_render_jsx_is_stdlib_only():
    src = (SCRIPTS / "render_jsx.py").read_text(encoding="utf-8")
    mods = set(re.findall(r"^\s*(?:import|from)\s+([a-zA-Z_][\w]*)", src, flags=re.M))
    assert mods <= {"argparse", "json", "re", "sys", "pathlib", "__future__"}, mods


# --------------------------------------------------------------------------
# Execution against a mock of the AE object model (Node)
# --------------------------------------------------------------------------

AE_MOCK = r"""
// Driver: node ae_mock.mjs SCRIPT.jsx 'OPTS_JSON'
// Runs SCRIPT `runs` times in one context (like re-running it in the same AE
// project) and prints {reports: [...], snapshots: [...]}.
import vm from "node:vm";
import { readFileSync } from "node:fs";

function installMock(OPTS) {
  var G = this;
  var unavailable = OPTS.unavailable || [];
  var pngFiles = OPTS.png_files || [];
  var omTemplates = OPTS.om_templates || ["Lossless"];
  var INDEXED = { "ADBE Effect Parade": 1, "ADBE Root Vectors Group": 1, "ADBE Vectors Group": 1 };
  var nextId = 1;
  var state = { suppress: 0, undo: 0, renders: 0, written: {} };

  function has(list, v) { for (var i = 0; i < list.length; i++) if (list[i] === v) return true; return false; }
  function defaultValue(mn) {
    if (mn === "ADBE Position" || mn === "ADBE Anchor Point") return [0, 0, 0];
    if (mn === "ADBE Scale") return [100, 100, 100];
    return 0;
  }
  function Prop(matchName, parent) {
    this.matchName = matchName; this.name = matchName; this.parent = parent;
    this.children = []; this.keys = []; this.value = defaultValue(matchName);
    this.expression = ""; this.canSetExpression = true;
    this.hasMax = matchName === "ADBE Glo2-0002"; this.maxValue = 100;
    this.numProperties = 0; this.numKeys = 0; this.stale = false;
  }
  Prop.prototype.check = function () { if (this.stale) throw new Error("stale reference: " + this.matchName); };
  Prop.prototype.property = function (k) {
    this.check();
    if (typeof k === "number") return this.children[k - 1] || null;
    for (var i = 0; i < this.children.length; i++)
      if (this.children[i].name === k || this.children[i].matchName === k) return this.children[i];
    if (INDEXED[this.matchName]) return null;
    var c = new Prop(k, this); this.children.push(c); this.numProperties = this.children.length; return c;
  };
  Prop.prototype.canAddProperty = function (mn) { this.check(); return !!INDEXED[this.matchName] && !has(unavailable, mn); };
  Prop.prototype.addProperty = function (mn) {
    if (!this.canAddProperty(mn)) throw new Error("cannot add " + mn);
    // AE invalidates references to the existing children of an indexed group:
    // replace each sibling with a fresh copy and mark the old object stale.
    for (var i = 0; i < this.children.length; i++) {
      var old = this.children[i], fresh = new Prop(old.matchName, this);
      for (var key in old) if (old.hasOwnProperty(key)) fresh[key] = old[key];
      for (var j = 0; j < fresh.children.length; j++) fresh.children[j].parent = fresh;
      old.stale = true; this.children[i] = fresh;
    }
    var c = new Prop(mn, this); this.children.push(c); this.numProperties = this.children.length; return c;
  };
  Prop.prototype.setValue = function (v) {
    this.check();
    if (this.keys.length) throw new Error("setValue on keyframed property " + this.matchName);
    if (v === undefined || v === null || (typeof v === "number" && isNaN(v))) throw new Error("bad value for " + this.matchName);
    this.value = v;
  };
  Prop.prototype.setValueAtTime = function (t, v) {
    this.check();
    if (typeof t !== "number" || isNaN(t)) throw new Error("bad key time for " + this.matchName);
    if (v instanceof Array) { for (var n = 0; n < v.length; n++) if (typeof v[n] !== "number" || isNaN(v[n])) throw new Error("bad key value"); }
    else if (typeof v !== "number" || isNaN(v)) throw new Error("bad key value for " + this.matchName);
    for (var i = 0; i < this.keys.length; i++) if (Math.abs(this.keys[i][0] - t) < 1e-9) { this.keys[i][1] = v; return; }
    this.keys.push([t, v]); this.keys.sort(function (a, b) { return a[0] - b[0]; }); this.numKeys = this.keys.length;
  };
  Prop.prototype.removeKey = function (i) {
    this.check();
    if (i < 1 || i > this.keys.length) throw new Error("no key " + i);
    this.keys.splice(i - 1, 1); this.numKeys = this.keys.length;
  };
  Prop.prototype.remove = function () {
    var a = this.parent.children;
    for (var i = 0; i < a.length; i++) if (a[i] === this) a.splice(i, 1);
    this.parent.numProperties = a.length;
  };

  function Layer(comp, source, kind) {
    this.containingComp = comp; this.source = source || null; this.kind = kind;
    this.name = source ? source.name : kind; this.comment = ""; this.root = new Prop("layer", null);
    this.startTime = 0; this.inPoint = 0; this.outPoint = comp.duration;
    this.adjustmentLayer = false; this.blendingMode = 0; this.enabled = true; this.index = 0;
  }
  Layer.prototype.property = function (k) { return this.root.property(k); };
  Layer.prototype.remove = function () {
    var a = this.containingComp._layers;
    for (var i = 0; i < a.length; i++) if (a[i] === this) a.splice(i, 1);
    this.containingComp._renumber();
  };
  Layer.prototype.replaceSource = function (item) { this.source = item; };

  function CompItem(name, w, h, par, dur, fps) {
    var self = this;
    this.id = nextId++; this.name = name; this.width = w; this.height = h; this.pixelAspect = par;
    this.duration = dur; this.frameRate = fps; this.frameDuration = 1 / fps; this.comment = "";
    this.bgColor = [0, 0, 0]; this._layers = []; this.numLayers = 0; this.typeName = "Composition";
    function add(source, kind) {
      var l = new Layer(self, source, kind); self._layers.unshift(l); self._renumber(); return l;
    }
    this.layers = {
      addShape: function () { return add(null, "shape"); },
      addSolid: function (color, nm, sw, sh, spar, sdur) {
        if (arguments.length < 5) throw new Error("addSolid needs color,name,w,h,par");
        var src = new FootageItem(nm, sw, sh, 0, 0); project._items.push(src);
        var l = add(src, "solid"); l.name = nm; return l;
      },
      addNull: function () { return add(null, "null"); },
      add: function (item) { if (!item) throw new Error("layers.add(null)"); return add(item, "av"); }
    };
  }
  CompItem.prototype._renumber = function () {
    for (var i = 0; i < this._layers.length; i++) this._layers[i].index = i + 1;
    this.numLayers = this._layers.length;
  };
  CompItem.prototype.layer = function (k) {
    if (typeof k === "number") { if (k < 1 || k > this._layers.length) throw new Error("layer index out of range"); return this._layers[k - 1]; }
    for (var i = 0; i < this._layers.length; i++) if (this._layers[i].name === k) return this._layers[i];
    return null;
  };

  function FootageItem(name, w, h, frames, fps) {
    var self = this;
    this.id = nextId++; this.name = name; this.width = w; this.height = h; this.comment = "";
    this.frames = frames; this.frameRate = fps || 30; this.duration = frames ? frames / this.frameRate : 0;
    this.typeName = "Footage"; this.file = null; this.replaced = 0;
    this.mainSource = { hasAlpha: true, alphaMode: 0, conformFrameRate: 0, file: null, reload: function () {} };
  }
  FootageItem.prototype._sync = function () {
    var fps = this.mainSource.conformFrameRate || 30;
    this.frameRate = fps; this.duration = this.frames / fps;
  };
  FootageItem.prototype.replaceWithSequence = function (file) { this.file = file; this.mainSource.file = file; this.replaced++; };
  function FolderItem(name) { this.id = nextId++; this.name = name; this.typeName = "Folder"; this.comment = ""; }

  function Folder(path) { this.fsName = String(path); this.absoluteURI = this.fsName; this.exists = !has(OPTS.missing_dirs || [], this.fsName); }
  Folder.prototype.getFiles = function () {
    var out = [];
    for (var i = pngFiles.length - 1; i >= 0; i--) out.push(new File(this.fsName + "/" + pngFiles[i]));
    return out;
  };
  Folder.prototype.create = function () { this.exists = true; return true; };
  function File(path) {
    this.fsName = String(path); this.absoluteURI = this.fsName;
    var cut = this.fsName.lastIndexOf("/");
    this.name = this.fsName.substring(cut + 1);
    this.parent = new Folder(cut > 0 ? this.fsName.substring(0, cut) : "/");
    this.exists = false; this.encoding = "";
  }
  File.prototype.open = function () { state.written[this.fsName] = ""; return true; };
  File.prototype.write = function (s) { state.written[this.fsName] += s; return true; };
  File.prototype.close = function () { return true; };

  function ImportOptions(file) { this.file = file; this.sequence = false; this.forceAlphabetical = false; this.importAs = 0; }
  ImportOptions.prototype.canImportAs = function () { return true; };

  var RQItemStatus = { WILL_CONTINUE: 1, NEEDS_OUTPUT: 2, UNQUEUED: 3, QUEUED: 4, RENDERING: 5, USER_STOPPED: 6, ERR_STOPPED: 7, DONE: 8 };
  function RQItem(comp) {
    var self = this;
    this.comp = comp; this.status = RQItemStatus.QUEUED; this.render = true;
    this.timeSpanStart = 0; this.timeSpanDuration = comp.duration;
    this.templates = ["Best Settings", "Current Settings"]; this.template = null; this.numOutputModules = 1;
    this.om = { templates: omTemplates, template: null, file: null, name: "Output Module 1",
      applyTemplate: function (n) { if (!has(omTemplates, n)) throw new Error("no OM template " + n); this.template = n; } };
  }
  RQItem.prototype.outputModule = function (i) { if (i !== 1) throw new Error("no OM " + i); return this.om; };
  RQItem.prototype.applyTemplate = function (n) { if (!has(this.templates, n)) throw new Error("no RS template " + n); this.template = n; };
  RQItem.prototype.remove = function () {
    var a = project.renderQueue._items;
    for (var i = 0; i < a.length; i++) if (a[i] === this) a.splice(i, 1);
    project.renderQueue.numItems = a.length;
  };

  var project = {
    _items: [], numItems: 0,
    item: function (i) { if (i < 1 || i > this._items.length) throw new Error("item index out of range"); return this._items[i - 1]; },
    items: {
      addComp: function (name, w, h, par, dur, fps) {
        if (arguments.length !== 6) throw new Error("addComp needs 6 args");
        if (!(w >= 4 && h >= 4 && dur > 0 && fps >= 1 && fps <= 99)) throw new Error("addComp bad args");
        var c = new CompItem(name, w, h, par, dur, fps); project._items.push(c); return c;
      }
    },
    importFile: function (io) {
      if (!io.sequence) throw new Error("expected a sequence import");
      var f = new FootageItem(io.file.name, OPTS.footage_px || 512, OPTS.footage_px || 512, pngFiles.length, 30);
      f.file = io.file; f.mainSource.file = io.file; project._items.push(f); return f;
    },
    renderQueue: {
      _items: [], numItems: 0,
      item: function (i) { if (i < 1 || i > this._items.length) throw new Error("rq index out of range"); return this._items[i - 1]; },
      items: { add: function (comp) { var r = new RQItem(comp); project.renderQueue._items.push(r); project.renderQueue.numItems = project.renderQueue._items.length; return r; } },
      render: function () {
        state.renders++;
        for (var i = 0; i < this._items.length; i++)
          if (this._items[i].render && this._items[i].status === RQItemStatus.QUEUED) this._items[i].status = RQItemStatus.DONE;
      }
    }
  };
  // numItems is read as a plain property; keep it live.
  Object.defineProperty(project, "numItems", { get: function () { return project._items.length; } });

  var pre = OPTS.comps || [];
  for (var p = 0; p < pre.length; p++)
    project.items.addComp(pre[p].name, pre[p].width, pre[p].height, 1, pre[p].duration, pre[p].frameRate);
  if (OPTS.foreign_rq_item) project.renderQueue.items.add(project._items[0]);

  G.app = {
    project: project,
    beginSuppressDialogs: function () { state.suppress++; },
    endSuppressDialogs: function (alert) { if (alert !== false) throw new Error("endSuppressDialogs(false) expected"); state.suppress--; },
    beginUndoGroup: function () { state.undo++; },
    endUndoGroup: function () { state.undo--; }
  };
  G.CompItem = CompItem; G.FootageItem = FootageItem; G.FolderItem = FolderItem;
  G.File = File; G.Folder = Folder; G.ImportOptions = ImportOptions;
  G.ImportAsType = { FOOTAGE: 1, COMP: 2, PROJECT: 3 };
  G.BlendingMode = { NORMAL: 0, ADD: 1, SCREEN: 2 };
  G.AlphaMode = { IGNORE: 1, STRAIGHT: 2, PREMULTIPLIED: 3 };
  G.LayerSamplingQuality = { BILINEAR: 1, BICUBIC: 2 };
  G.LayerQuality = { BEST: 1, DRAFT: 2 };
  G.KeyframeInterpolationType = { LINEAR: 1, BEZIER: 2, HOLD: 3 };
  G.RQItemStatus = RQItemStatus;

  function effects(layer) {
    var out = [], parade = null;
    for (var i = 0; i < layer.root.children.length; i++) if (layer.root.children[i].matchName === "ADBE Effect Parade") parade = layer.root.children[i];
    if (parade) for (var j = 0; j < parade.children.length; j++) out.push(parade.children[j].matchName + "|" + parade.children[j].name);
    return out;
  }
  function tree(p) {
    var kids = [];
    for (var i = 0; i < p.children.length; i++) kids.push(tree(p.children[i]));
    return { mn: p.matchName, name: p.name, keys: p.keys.length, value: p.value, expr: p.expression, kids: kids };
  }
  G.__markDone = function () { for (var i = 0; i < project.renderQueue._items.length; i++) project.renderQueue._items[i].status = RQItemStatus.DONE; };
  G.__snapshot = function () {
    var comps = [], footage = [], rq = [];
    for (var i = 0; i < project._items.length; i++) {
      var it = project._items[i];
      if (it instanceof CompItem) {
        var layers = [];
        for (var j = 0; j < it._layers.length; j++) {
          var l = it._layers[j];
          layers.push({ comment: l.comment, name: l.name, kind: l.kind, startTime: l.startTime,
            source: l.source ? l.source.name : null, adjustment: l.adjustmentLayer,
            effects: effects(l), props: tree(l.root) });
        }
        comps.push({ name: it.name, width: it.width, height: it.height, duration: it.duration, frameRate: it.frameRate, layers: layers });
      } else if (it instanceof FootageItem) {
        footage.push({ name: it.name, comment: it.comment, frames: it.frames,
          conform: it.mainSource.conformFrameRate, file: it.file ? it.file.fsName : null });
      }
    }
    for (var r = 0; r < project.renderQueue._items.length; r++) {
      var q = project.renderQueue._items[r];
      rq.push({ comp: q.comp.name, render: q.render, status: q.status, template: q.template,
        om_template: q.om.template, file: q.om.file ? q.om.file.fsName : null,
        start: q.timeSpanStart, duration: q.timeSpanDuration });
    }
    return JSON.stringify({ comps: comps, footage: footage, rq: rq, items: project._items.length,
      suppress: state.suppress, undo: state.undo, renders: state.renders, written: state.written });
  };
}

const src = readFileSync(process.argv[2], "utf8");
const opts = JSON.parse(process.argv[3] || "{}");
const ctx = vm.createContext({});
vm.runInContext("(" + installMock.toString() + ").call(this, " + JSON.stringify(opts) + ");", ctx);
const out = { reports: [], snapshots: [] };
for (let i = 0; i < (opts.runs || 2); i++) {
  const result = vm.runInContext(src, ctx, { filename: process.argv[2] });
  if (typeof result !== "string") throw new Error("script result is not a string: " + typeof result);
  out.reports.push(JSON.parse(result));
  out.snapshots.push(JSON.parse(vm.runInContext("__snapshot()", ctx)));
  if (opts.mark_done_between) vm.runInContext("__markDone()", ctx);
}
console.log(JSON.stringify(out));
"""


@pytest.fixture
def run_mock(tmp_path):
    mock = tmp_path / "ae_mock.mjs"
    mock.write_text(AE_MOCK, encoding="utf-8")

    def _run(source: str, opts=None) -> dict:
        script = tmp_path / "script.jsx"
        script.write_text(source, encoding="utf-8")
        res = subprocess.run(["node", str(mock), str(script), json.dumps(opts or {})],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stderr
        return json.loads(res.stdout)
    return _run


def test_json_serializer(run_mock):
    value = {
        "s": "quote \" backslash \\ slash / nl \n tab \t cr \r nul \u0000 bell \u0007",
        "u": "\u00e9 \u706b \u2028 \u2029 \U0001f525",
        "n": [0, -1, 1.5, 1e21, 1e-7, 16 / 30],
        "b": [True, False, None],
        "nested": {"a": [], "o": {}, "deep": [[1, [2, {"k": "v"}]]]},
        "key \"q\"": 1,
    }
    src = read("rgvfx_lib") + "\nRGVFX_json({v: " + json.dumps(value) + \
        ", nan: 0/0, inf: 1/0, undef: undefined, fn: function () {}, arr: [undefined, 0/0]});\n"
    out = run_mock(src, {"runs": 1})["reports"][0]
    assert out["v"] == value
    assert out["nan"] is None and out["inf"] is None
    assert "undef" not in out and "fn" not in out
    assert out["arr"] == [None, None]
    # The serialized text itself is plain ASCII (safe for any bridge/encoding).
    src2 = read("rgvfx_lib") + "\nRGVFX_json([RGVFX_json(" + json.dumps(value["u"]) + ")]);\n"
    inner = run_mock(src2, {"runs": 1})["reports"][0][0]
    inner.encode("ascii")
    assert json.loads(inner) == value["u"]


@pytest.mark.parametrize("recipe", RECIPES)
def test_mock_run_twice_is_idempotent(run_mock, recipe):
    out = run_mock(render(recipe), MOCK_OPTS[recipe])
    first, second = out["reports"]
    snap1, snap2 = out["snapshots"]
    for rep in (first, second):
        assert rep.get("errors", []) == [], rep
        assert rep["missing_effects"] == []
        for key in ("created", "updated", "missing_effects", "warnings"):
            assert isinstance(rep[key], list)
    assert first["created"], "first run must create something"
    assert second["created"] == [], "second run must not create anything"
    assert second["updated"], "second run must report what it updated"
    assert sorted(first["created"] + first["updated"]) == sorted(second["updated"])
    # Same project content after the re-run: no duplicate comps, layers,
    # effects, keyframes, footage or render-queue items.
    assert snap1 == snap2
    assert snap2["suppress"] == 0 and snap2["undo"] == 0
    eid = CFGS[recipe]["effect_id"]
    suffix = {"hitspark": "hitspark", "glow_grade": "grade", "cel_finish": "cel",
              "sheet_comp": "sheet"}[recipe]
    comp = next(c for c in snap2["comps"] if c["name"] == f"RGVFX_{eid}_{suffix}")
    tags = [l["comment"] for l in comp["layers"]]
    assert len(tags) == len(set(tags))
    assert all(re.fullmatch(rf"RGVFX:{eid}:[a-z0-9_]+", t) for t in tags), tags


def test_mock_hitspark_content(run_mock):
    out = run_mock(render("hitspark"), {"runs": 1})
    rep, snap = out["reports"][0], out["snapshots"][0]
    comp = snap["comps"][0]
    assert comp["name"] == "RGVFX_lightning_hitspark_t1_hitspark"
    assert (comp["width"], comp["height"], comp["frameRate"]) == (256, 256, 30)
    assert comp["duration"] == pytest.approx(16 / 30)
    by_tag = {l["comment"].split(":")[-1]: l for l in comp["layers"]}
    assert {"star", "streaks", "glow"} <= set(by_tag)
    glows = by_tag["glow"]["effects"]
    assert [g.split("|")[0] for g in glows] == ["ADBE Glo2", "ADBE Glo2"]
    assert len(set(glows)) == 2
    text = json.dumps(comp)
    assert "ADBE Vector Shape - Star" in text
    assert "posterizeTime(15)" in text
    # Impact (peak) lands in the first 25% of the effect.
    assert rep["info"]["impact_frame"] <= 0.25 * 16
    assert rep["info"]["comp"] == comp["name"]


def test_mock_hitspark_updates_on_changed_cfg(run_mock):
    """A re-run with new values updates the same comp and layers."""
    a = render("hitspark")
    b = render("hitspark", dict(CFGS["hitspark"], cell_px=512, frames=8))
    script = a + "\n" + b  # the second copy of the lib resets RGVFX_report
    out = run_mock(script, {"runs": 1})
    snap = out["snapshots"][0]
    assert len(snap["comps"]) == 1
    comp = snap["comps"][0]
    assert (comp["width"], comp["height"]) == (512, 512)
    assert comp["duration"] == pytest.approx(8 / 30)
    assert len(comp["layers"]) == 3
    assert out["reports"][0]["created"] == []


def test_mock_missing_effect_is_reported_not_thrown(run_mock):
    out = run_mock(render("hitspark"), {"unavailable": ["ADBE Glo2"]})
    for rep in out["reports"]:
        assert rep["missing_effects"] == ["ADBE Glo2"]
        assert rep.get("errors", []) == []
    assert out["snapshots"][0] == out["snapshots"][1]
    out = run_mock(render("glow_grade"),
                   {"png_files": PNG_FILES, "unavailable": ["ADBE CurvesCustom"]})
    rep = out["reports"][0]
    assert rep["missing_effects"] == ["ADBE CurvesCustom"]
    layer = out["snapshots"][0]["comps"][0]["layers"][0]
    assert [e.split("|")[0] for e in layer["effects"]] == ["ADBE Glo2", "ADBE Glo2"]


def test_mock_glow_grade_content(run_mock):
    out = run_mock(render("glow_grade"), {"png_files": PNG_FILES})
    rep, snap = out["reports"][0], out["snapshots"][1]
    assert len(snap["footage"]) == 1
    foot = snap["footage"][0]
    assert foot["file"].endswith("/frame_0001.png")  # first file by name
    assert foot["conform"] == 30
    assert foot["comment"] == "RGVFX:fire_slash_t3:frames"
    comp = snap["comps"][0]
    assert comp["name"] == "RGVFX_fire_slash_t3_grade"
    assert len(comp["layers"]) == 1
    assert [e.split("|")[0] for e in comp["layers"][0]["effects"]] == \
        ["ADBE Glo2", "ADBE Glo2", "ADBE CurvesCustom"]
    assert rep["warnings"] == []


def test_mock_glow_grade_missing_frames(run_mock):
    out = run_mock(render("glow_grade"), {"png_files": []})
    for rep in out["reports"]:
        assert any("frames_missing" in e for e in rep["errors"])
    assert out["snapshots"][1]["footage"] == []
    assert out["snapshots"][1]["suppress"] == 0
    out = run_mock(render("glow_grade"),
                   {"png_files": PNG_FILES[:10]})
    assert any("frame_count_mismatch" in w for w in out["reports"][0]["warnings"])


def test_mock_sheet_layout_and_render_queue(run_mock):
    out = run_mock(render("sheet_comp"), MOCK_OPTS["sheet_comp"])
    rep, snap = out["reports"][0], out["snapshots"][1]
    comp = next(c for c in snap["comps"] if c["name"] == "RGVFX_fire_slash_t3_sheet")
    assert (comp["width"], comp["height"]) == (1024, 1024)
    assert len(comp["layers"]) == 16
    cells = {int(l["comment"].rsplit("_", 1)[1]): l for l in comp["layers"]}
    assert sorted(cells) == list(range(16))

    def child(layer, group, name):
        g = next(k for k in layer["props"]["kids"] if k["mn"] == group)
        return next(k for k in g["kids"] if k["mn"] == name)["value"]

    for i, layer in cells.items():
        assert layer["source"] == SOURCE_COMP["name"]
        assert layer["startTime"] == pytest.approx(-i / 30)
        pos = child(layer, "ADBE Transform Group", "ADBE Position")
        assert pos[:2] == [pytest.approx((i % 4 + 0.5) * 256), pytest.approx((i // 4 + 0.5) * 256)]
        scale = child(layer, "ADBE Transform Group", "ADBE Scale")
        assert scale[:2] == [pytest.approx(50), pytest.approx(50)]  # 512 source -> 256 cell
    assert len(snap["rq"]) == 1
    rq = snap["rq"][0]
    assert rq["comp"] == comp["name"]
    assert rq["om_template"] == "RGVFX PNG RGBA Straight"
    assert rq["file"] == CFGS["sheet_comp"]["out_path"]
    assert rq["start"] == 0 and rq["duration"] == pytest.approx(1 / 30)
    assert rq["render"] is True
    assert snap["renders"] == 0  # queued only; rendering is opt-in (CFG.render)
    assert rep["warnings"] == []


def test_mock_sheet_om_template_missing(run_mock):
    out = run_mock(render("sheet_comp"), {"comps": [SOURCE_COMP], "om_templates": ["Lossless"]})
    for rep in out["reports"]:
        assert any(w.startswith("om_template_missing") for w in rep["warnings"])
        assert rep.get("errors", []) == []
    snap = out["snapshots"][1]
    assert len(snap["rq"]) == 1
    assert snap["rq"][0]["render"] is False
    assert snap["rq"][0]["om_template"] is None
    assert snap["renders"] == 0
    # Even when asked to render, a missing template means no render.
    out = run_mock(render("sheet_comp", dict(CFGS["sheet_comp"], render=True)),
                   {"comps": [SOURCE_COMP], "om_templates": ["Lossless"]})
    assert out["snapshots"][1]["renders"] == 0


def test_mock_sheet_custom_template_and_render(run_mock):
    cfg = dict(CFGS["sheet_comp"], om_template="My PNG", render=True)
    out = run_mock(render("sheet_comp", cfg), {"comps": [SOURCE_COMP], "om_templates": ["My PNG"], "runs": 1})
    snap = out["snapshots"][0]
    assert snap["rq"][0]["om_template"] == "My PNG"
    assert snap["renders"] == 1
    # Never start the queue when the user has other items queued.
    out = run_mock(render("sheet_comp", cfg),
                   {"comps": [SOURCE_COMP], "om_templates": ["My PNG"], "runs": 1, "foreign_rq_item": True})
    assert out["snapshots"][0]["renders"] == 0
    assert any(w.startswith("render_skipped") for w in out["reports"][0]["warnings"])
    assert len(out["snapshots"][0]["rq"]) == 2


def test_mock_sheet_finished_queue_item_is_replaced_not_duplicated(run_mock):
    opts = dict(MOCK_OPTS["sheet_comp"], mark_done_between=True, runs=3)
    out = run_mock(render("sheet_comp"), opts)
    for snap in out["snapshots"]:
        assert len(snap["rq"]) == 1
        assert snap["rq"][0]["render"] is True
    assert out["reports"][2].get("errors", []) == []


def test_mock_sheet_source_missing_and_partial_grid(run_mock):
    out = run_mock(render("sheet_comp"), {"om_templates": ["RGVFX PNG RGBA Straight"]})
    assert any("source_comp_missing" in e for e in out["reports"][0]["errors"])
    assert out["snapshots"][1]["rq"] == []
    # Shrinking the grid on a re-run removes the surplus tagged cells.
    lib_and_first = render("sheet_comp")
    second = render("sheet_comp", dict(CFGS["sheet_comp"], grid=2, frames=4))
    script = lib_and_first + "\n" + second
    out = run_mock(script, dict(MOCK_OPTS["sheet_comp"], runs=1))
    comp = next(c for c in out["snapshots"][0]["comps"] if c["name"].endswith("_sheet"))
    assert len(comp["layers"]) == 4
    assert (comp["width"], comp["height"]) == (512, 512)
    # More frames than cells: warn and fill the grid only.
    out = run_mock(render("sheet_comp", dict(CFGS["sheet_comp"], grid=2)),
                   dict(MOCK_OPTS["sheet_comp"], runs=1))
    assert any(w.startswith("frames_exceed_grid") for w in out["reports"][0]["warnings"])
    assert len(next(c for c in out["snapshots"][0]["comps"]
                    if c["name"].endswith("_sheet"))["layers"]) == 4


def test_mock_unrendered_recipe_reports_error(run_mock):
    """Running a recipe without render_jsx (CFG still null) fails softly."""
    out = run_mock(read("rgvfx_lib") + "\n" + read("hitspark"), {"runs": 1})
    assert out["reports"][0]["errors"]
    assert out["snapshots"][0]["suppress"] == 0
    assert out["snapshots"][0]["comps"] == []


def test_mock_report_file_written(run_mock):
    cfg = dict(CFGS["hitspark"], report_path="/tmp/rgvfx/x/ae/report.json")
    out = run_mock(render("hitspark", cfg), {"runs": 1})
    written = out["snapshots"][0]["written"]
    assert json.loads(written["/tmp/rgvfx/x/ae/report.json"])["created"] == out["reports"][0]["created"]


def test_mock_cel_finish_content(run_mock):
    out = run_mock(render("cel_finish", dict(CFGS["cel_finish"], glow=True)), {"png_files": PNG_FILES})
    rep, snap = out["reports"][0], out["snapshots"][1]
    assert rep.get("errors", []) == []
    comp = snap["comps"][0]
    assert comp["name"] == "RGVFX_lightning_strike_cel"
    assert [e.split("|")[0] for e in comp["layers"][0]["effects"]] == [
        "ADBE Turbulent Displace", "ADBE Roughen Edges", "ADBE Posterize Time", "ADBE Glo2", "ADBE Glo2"]
    assert rep["info"]["step_fps"] == 15
    assert any("cel_finish_untuned" in n for n in rep["notes"])


def test_mock_cel_finish_without_glow_or_effects(run_mock):
    out = run_mock(render("cel_finish"), {"png_files": PNG_FILES,
                                          "unavailable": ["ADBE Roughen Edges"]})
    rep = out["reports"][0]
    assert rep["missing_effects"] == ["ADBE Roughen Edges"] and rep.get("errors", []) == []
    layer = out["snapshots"][0]["comps"][0]["layers"][0]
    assert [e.split("|")[0] for e in layer["effects"]] == ["ADBE Turbulent Displace", "ADBE Posterize Time"]


def test_cel_finish_boils_the_roughen_edges_evolution():
    """-0011 is Roughen Edges' Evolution Options group; Evolution itself is -0009."""
    src = read("cel_finish")
    assert '"ADBE Roughen Edges-0009"' in src
    assert '"ADBE Roughen Edges-0011"' not in src
