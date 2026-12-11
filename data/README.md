# Data

| Path | Content |
|---|---|
| `sourcecode/<id>.sol` | Solidity sources of the 273 contracts, from the reentrancy set of the [Messi-Q Smart Contract Dataset](https://github.com/Messi-Q/Smart-Contract-Dataset) |
| `hex/<id>.txt` | runtime bytecode of one contract per file (the input to every experiment) |
| `labels.csv` | `contract,label` with 1 = reentrant (73) and 0 = safe (200), checked against the dataset's original label and name files |
| `manifest.csv` | for each file: which contract the bytecode belongs to, how many contracts the file has, the compiler, and the optimizer setting |
| `compile_single.sh` | the script used to compile one source to runtime bytecode (`solc --bin-runtime`; it asks which contract to keep when a file has several) |
| `build_manifest.js` | rebuilds `manifest.csv` by recompiling every source and matching the bytecode |
| `creation/<id>.txt` | `solc --bin` (creation) output of the earlier 301-contract set; not used in the paper's experiments, kept to reproduce CORRECTIONS.md item 5 |

## Provenance

The 273 contracts are the curated reentrancy subset of Messi-Q, after excluding 28 contracts with compilation problems or ambiguous labels.

`manifest.csv` was built by recompiling every source with solc-js and comparing each contract's runtime bytecode with `hex/<id>.txt`. The trailing metadata record is excluded from the comparison, because its hash depends on the file path used at compile time.

All 273 match exactly one contract, with the optimizer off:

| Compiler | Contracts |
|---|---|
| solc 0.4.25 | 270 |
| solc 0.4.24 | 1 (3211, Fomo3d; its pragma requires exactly 0.4.24) |
| solc 0.4.21 | 1 (2308, Kleros) |
| solc 0.4.18–0.4.20 | 1 (3, NIZIGEN; these three versions give identical code) |

Four source files hold two deployable contracts (3270, 5629, 40342, 40357); the manifest names the one kept.

To rebuild the manifest:

```bash
for v in 0.4.25 0.4.24 0.4.21 0.4.20; do
  mkdir -p solc-$v && echo '{}' > solc-$v/package.json && npm install --prefix solc-$v solc@$v
done
node data/build_manifest.js data/sourcecode data/hex data/manifest.csv solc-0.4.25 solc-0.4.24 solc-0.4.21 solc-0.4.20
```
