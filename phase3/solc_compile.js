// Compile one solc standard-JSON input with solc-js.
// stdin:  {"solc": "<path to node_modules/solc>", "roots": ["<repo root>", ...], "input": {...}}
// stdout: the compiler's standard-JSON output.
// Imports are read from the first root that holds the requested path.
const fs = require("fs");
const path = require("path");
const req = JSON.parse(fs.readFileSync(0, "utf8"));
const solc = require(req.solc);
function findImports(p) {
  for (const r of req.roots) {
    const f = path.join(r, p);
    if (fs.existsSync(f)) return { contents: fs.readFileSync(f, "utf8") };
  }
  return { error: "not found: " + p };
}
process.stdout.write(solc.compile(JSON.stringify(req.input), { import: findImports }));
