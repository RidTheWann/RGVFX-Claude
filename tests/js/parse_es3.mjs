// Parse each file given on the command line as strict ES3 (the ExtendScript
// baseline). Exit 0 when every file parses, 1 otherwise.
//
// Usage: node tests/js/parse_es3.mjs FILE [FILE...]
//
// Stricter than plain `ecmaVersion: 3`:
//   - reserved words are rejected as identifiers AND as property names
//     (allowReserved: "never"), which is how old ES3 engines behave;
//   - trailing commas in array/object literals are rejected, because
//     ExtendScript miscounts array length or fails on them.
// ExtendScript-only syntax (#include, #target, XML literals) is not allowed.
import { readFileSync } from "node:fs";
import { parse } from "acorn";

const files = process.argv.slice(2);
if (files.length === 0) {
  console.error("usage: parse_es3.mjs FILE [FILE...]");
  process.exit(2);
}

let failed = false;
for (const file of files) {
  let src;
  try {
    src = readFileSync(file, "utf8");
  } catch (err) {
    console.error(`${file}: cannot read: ${err.message}`);
    failed = true;
    continue;
  }
  try {
    parse(src, {
      ecmaVersion: 3,
      sourceType: "script",
      allowReserved: "never",
      locations: true,
      onTrailingComma(pos, loc) {
        const err = new SyntaxError(`Trailing comma (${loc.line}:${loc.column})`);
        throw err;
      },
    });
  } catch (err) {
    console.error(`${file}: not valid ES3: ${err.message}`);
    failed = true;
  }
}
process.exit(failed ? 1 : 0);
