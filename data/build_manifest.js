// Record, for each source file, which contract and which compiler produced the
// stored runtime bytecode in data/hex.
//
//   for v in 0.4.25 0.4.24 0.4.21 0.4.20; do
//     mkdir -p solc-$v && echo '{}' > solc-$v/package.json && npm install --prefix solc-$v solc@$v
//   done
//   node data/build_manifest.js data/sourcecode data/hex data/manifest.csv \
//        solc-0.4.25 solc-0.4.24 solc-0.4.21 solc-0.4.20
//
// Each .sol file is compiled with each listed compiler in turn (optimizer off, as
// `solc --bin-runtime`) until one contract's runtime bytecode equals
// data/hex/<name>.txt. The trailing metadata record is removed before comparing:
// its Swarm hash depends on the file path used at compile time.
const fs = require("fs");
const path = require("path");

const [srcDir, hexDir, outCsv, ...solcDirs] = process.argv.slice(2);
if (!srcDir || !hexDir || !outCsv || !solcDirs.length) {
  console.error("usage: node data/build_manifest.js <sourcecode dir> <hex dir> <out.csv> <solc dir> [<solc dir> ...]");
  process.exit(1);
}
const compilers = solcDirs.map((d) => require(path.resolve(d, "node_modules", "solc")));

// solc 0.4.x record: a1 65 'bzzr0' 58 20 <32-byte hash> 00 29  (43 bytes = 86 hex chars)
const META = /a165627a7a72305820[0-9a-f]{64}0029$/;
const strip = (h) => h.trim().toLowerCase().replace(/^0x/, "").replace(META, "");

const rows = [["contract_file", "contract_name", "contracts_in_file", "compiler", "optimizer"]];
const unmatched = [];
const files = fs.readdirSync(srcDir).filter((f) => f.endsWith(".sol")).sort((a, b) => parseInt(a) - parseInt(b));
for (const f of files) {
  const stem = path.basename(f, ".sol");
  const hexPath = path.join(hexDir, stem + ".txt");
  if (!fs.existsSync(hexPath)) continue;
  const want = strip(fs.readFileSync(hexPath, "utf8"));
  const src = fs.readFileSync(path.join(srcDir, f), "utf8");
  let row = null;
  for (const solc of compilers) {
    const out = solc.compile({ sources: { [f]: src } }, 0);
    const contracts = out.contracts || {};
    const hit = Object.keys(contracts).filter((n) => strip(contracts[n].runtimeBytecode || "") === want);
    if (hit.length === 1) {
      row = [stem, hit[0].split(":").pop(), String(Object.keys(contracts).length), solc.version().split("+")[0], "off"];
      break;
    }
  }
  if (row) rows.push(row);
  else { rows.push([stem, "", "", "no match", ""]); unmatched.push(stem); }
}
fs.writeFileSync(outCsv, rows.map((r) => r.join(",")).join("\n") + "\n");
console.log(`${rows.length - 1 - unmatched.length} of ${rows.length - 1} files matched` +
            (unmatched.length ? `; no match: ${unmatched.join(" ")}` : "") + `; wrote ${outCsv}`);
