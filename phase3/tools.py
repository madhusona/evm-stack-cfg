"""
Run every CFG tool of PROTOCOL.md, Amendment 2 (A2.4) on a folder of runtime
bytecodes, each contract in its own process with a time limit, and record
jump edges as (jump pc, target pc), jump-site states where the tool reports
them, wall time, peak memory (max RSS of that process) and failures.

    python -m phase3.tools --in-dir DIR --out DIR --tools backward,stack,stackset,ethersolve,evmlisa \
        [--ethersolve-jar PATH] [--evmlisa-jar PATH] [--timeout 300] [--k 16]
        [--lisa-stack-size H] [--lisa-stack-set-size L] [--label NAME]

--lisa-stack-size and --lisa-stack-set-size give EVM-LiSA's --stack-size and
--stack-set-size (PROTOCOL.md, Amendment 3, A3.A); left out, EVM-LiSA uses its
defaults (32 and 8). Run variants with --label, e.g. --label l16.

All tools get the same bytes: the runtime bytecode with the solc metadata
record removed (strip_solc_metadata). Writes <out>/<tool>.json:
  {contract: {"status": ok|timeout|crash|rejected|no_output, "seconds", "max_rss_mb",
              "edges": [[pc, target], ...], "states": {...}, "raw": path}}
Finished contracts are skipped when rerun.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from evm_cfg_plus import load_bytecode, strip_solc_metadata  # noqa: E402

OURS = ("backward", "stack", "stackset")
MEM_LIMIT_GB = 8


# ---------------------------------------------------------------- process runner

def measured(cmd, timeout, cwd=None):
    """Run cmd; return (status, seconds, max_rss_mb, stdout+stderr tail)."""
    t0 = time.time()
    with tempfile.TemporaryFile() as log:
        p = subprocess.Popen(cmd, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        deadline = t0 + timeout
        status, rss = None, 0.0
        while True:
            pid, st, ru = os.wait4(p.pid, os.WNOHANG)
            if pid:
                rss = ru.ru_maxrss / 1024.0            # kB on Linux
                status = "ok" if os.waitstatus_to_exitcode(st) == 0 else "crash"
                break
            if time.time() > deadline:
                os.killpg(p.pid, signal.SIGKILL)
                _, st, ru = os.wait4(p.pid, 0)
                rss = ru.ru_maxrss / 1024.0
                status = "timeout"
                break
            time.sleep(0.02)
        log.seek(0)
        tail = log.read()[-2000:].decode("utf-8", "replace")
    return status, round(time.time() - t0, 3), round(rss, 1), tail


# ---------------------------------------------------------------- adapters

def ours_edges(path):
    o = json.load(open(path))
    start = {b["id"]: b["start_pc"] for b in o["blocks"]}
    last = {b["id"]: b["instrs"][-1]["pc"] for b in o["blocks"] if b["instrs"]}
    edges = sorted({(last[e["src"]], start[e["dst"]]) for e in o["edges"]
                    if e["kind"] in ("jump", "cond_true") and e["dst"] is not None})
    states = {str(s["pc"]): s["state"] for s in o.get("jump_sites", [])}
    return edges, states, o.get("analysis", {})


def ethersolve_edges(path):
    """runtimeCfg.nodes / successors -> jump and cond_true edges. Successors of
    a JUMPI that equal its fall-through block are the false branch; edges into
    the artificial exit node are dropped."""
    o = json.load(open(path))
    cfg = o["runtimeCfg"]
    nodes = {n["offset"]: n for n in cfg["nodes"]}
    exits = {n["offset"] for n in cfg["nodes"] if n["type"] == "exit"}
    edges = set()
    for s in cfg["successors"]:
        n = nodes.get(s["from"])
        if not n or not n.get("parsedOpcodes"):
            continue
        last = n["parsedOpcodes"].strip().splitlines()[-1]
        m = re.match(r"\s*(\d+):\s*(\w+)", last)
        if not m or m.group(2) not in ("JUMP", "JUMPI"):
            continue
        pc, op = int(m.group(1)), m.group(2)
        fall = n["offset"] + n["length"]
        for t in s["to"]:
            if t in exits or (op == "JUMPI" and t == fall):
                continue
            edges.add((pc, t))
    return sorted(edges), {}, {"build_report": cfg.get("buildReport", {})}


def _lisa_positions(code: bytes):
    """EVM-LiSA numbers instructions by token position in its mnemonic listing
    (an opcode is one token, a PUSH operand another). Returns two maps from
    such a position to (pc, mnemonic): {"pc": identity, "token": token index}."""
    from evm_cfg_plus import disassemble
    ident, token, k = {}, {}, 0
    for i in disassemble(code):
        ident[i.pc] = (i.pc, i.name)
        token[k] = (i.pc, i.name)
        k += 2 if (i.name.startswith("PUSH") and i.name != "PUSH0") else 1
    return {"pc": ident, "token": token}


def _lisa_translate(raw_edges, code: bytes):
    """Map (source, target) positions to real pcs. A numbering is admissible
    if every position exists and every source is a JUMP/JUMPI; among
    admissible numberings the one with the most JUMPDEST (or JUMPI
    fall-through) targets wins. A target that is not a JUMPDEST is kept: it is
    a wrong edge for the scoring to count, not a mapping failure. Raises if no
    numbering is admissible, or if two give different edges with equal support."""
    best = []
    for scheme, m in _lisa_positions(code).items():
        if not all(a in m and b in m and m[a][1] in ("JUMP", "JUMPI") for a, b in raw_edges):
            continue
        out = {(m[a][0], m[b][0]) for a, b in raw_edges}
        support = sum(1 for a, b in raw_edges
                      if m[b][1] == "JUMPDEST" or (m[a][1] == "JUMPI" and m[b][0] == m[a][0] + 1))
        best.append((support, scheme, out))
    if not best:
        raise ValueError("EVM-LiSA positions match neither pc nor token numbering")
    best.sort(key=lambda t: -t[0])
    if len(best) > 1 and best[0][0] == best[1][0] and best[0][2] != best[1][2]:
        raise ValueError("EVM-LiSA positions: pc and token numbering both fit with different edges")
    return best[0][2], best[0][1]


def evmlisa_dot_edges(dot_path, code: bytes):
    """EVM-LiSA's analysis graph, one node per instruction: JUMP gives every
    successor; JUMPI every successor except its fall-through."""
    text = open(dot_path, errors="replace").read()
    op = {int(m.group(1)): m.group(2) for m in
          re.finditer(r'"node(\d+)" \[shape="rect",color="\w+",label=<([A-Z][A-Z0-9]*)', text)}
    raw = [(int(a), int(b)) for a, b in re.findall(r'"node(\d+)" -> "node(\d+)"', text)
           if op.get(int(a)) in ("JUMP", "JUMPI")]
    edges, scheme = _lisa_translate(raw, code)
    return sorted((a, b) for a, b in edges if not (b == a + 1 and _op_at(code, a) == "JUMPI")), scheme


def _op_at(code, pc):
    from evm_cfg_plus import disassemble
    return {i.pc: i.name for i in disassemble(code)}.get(pc)


def evmlisa_edges(path):
    """EVM-LiSA: edges are read from its analysis graph (the
    untyped_program*.dot next to results.json, one node per instruction), the
    CFG it analysed. Its edge count must equal EVM-LiSA's own
    statistics.total_edges, or the output is refused. (results.json's
    basic_blocks, written only when an ABI is given, is a display view that
    can drop edges, and is not used.) Positions are mapped to pcs by
    _lisa_translate."""
    o = json.load(open(path))
    d = os.path.dirname(path)
    code_hex = o.get("bytecode") if isinstance(o.get("bytecode"), str) else None
    if not code_hex:
        hexfile = [f for f in os.listdir(os.path.dirname(d)) if f.endswith(".hex")]
        code_hex = open(os.path.join(os.path.dirname(d), hexfile[0])).read().strip()
    code = bytes.fromhex(code_hex[2:] if code_hex.startswith("0x") else code_hex)
    stats = o.get("statistics", {})
    dots = [os.path.join(d, f) for f in os.listdir(d) if f.startswith("untyped_program") and f.endswith(".dot")]
    if len(dots) != 1:
        raise ValueError(f"{len(dots)} analysis graphs next to {path}")
    n_dot = len(re.findall(r'"node\d+" -> "node\d+"', open(dots[0], errors="replace").read()))
    if isinstance(stats.get("total_edges"), int) and n_dot != stats["total_edges"]:
        raise ValueError(f"analysis graph has {n_dot} edges, EVM-LiSA reports {stats['total_edges']}")
    edges, scheme = evmlisa_dot_edges(dots[0], code)
    return edges, {}, {"statistics": stats, "source": "analysis_graph", "numbering": scheme}


# ---------------------------------------------------------------- per-tool commands

def run_one(tool, name, hexpath, workdir, args):
    """Returns the record for one contract."""
    hexpath, workdir = os.path.abspath(hexpath), os.path.abspath(workdir)
    os.makedirs(workdir, exist_ok=True)
    if tool in OURS:
        out = os.path.join(workdir, f"{name}.json")
        cmd = [sys.executable, os.path.join(ROOT, "evm_cfg_plus.py"), hexpath, "--resolver", tool,
               "--json-out", out]
        if tool == "backward":
            cmd += ["--L", "5"]
        if tool == "stackset":
            cmd += ["--k", str(args.k)]
        adapter = ours_edges
    elif tool == "ethersolve":
        out_name = f"{name}.json"
        out = os.path.join(workdir, out_name)
        cmd = ["java", f"-Xmx{MEM_LIMIT_GB}g", "-jar", os.path.abspath(args.ethersolve_jar), "-r", "-j",
               "-o", out_name, os.path.abspath(hexpath)]
        adapter = ethersolve_edges
    elif tool == "evmlisa":
        # EVM-LiSA runs in a short temporary folder on an input named c.hex, and
        # its output is copied to raw/evmlisa/<name>/ afterwards. Two reasons
        # (PROTOCOL.md, Amendment 2, D1): (1) LiSA names the analysis graph after
        # the full path of its .opcode file, and with a long path (a contract
        # name repeated three times) the name passes the 255-byte file-name
        # limit and the graph is silently not written; (2) an input named like
        # an Ethereum address makes EVM-LiSA bind ADDRESS to that address, so
        # deployed contracts would be analysed differently from the others.
        odir = os.path.join(workdir, name)
        shutil.rmtree(odir, ignore_errors=True)
        tmp = tempfile.mkdtemp(prefix="lisa", dir="/tmp" if os.path.isdir("/tmp") else None)
        if len(os.path.join(tmp, "c", "c.opcode")) > 120:
            raise RuntimeError(f"temporary folder path too long for EVM-LiSA: {tmp}")
        bpath = os.path.join(tmp, "c.hex")
        with open(hexpath) as fh, open(bpath, "w") as w:
            w.write("0x" + fh.read().strip())
        cmd = ["java", f"-Xmx{MEM_LIMIT_GB}g", "-jar", os.path.abspath(args.evmlisa_jar),
               "--bytecode-path", bpath, "--output-directory-path", tmp]
        if getattr(args, "lisa_stack_size", 0):
            cmd += ["--stack-size", str(getattr(args, "lisa_stack_size", 0))]
        if getattr(args, "lisa_stack_set_size", 0):
            cmd += ["--stack-set-size", str(getattr(args, "lisa_stack_set_size", 0))]
        out = None
        adapter = evmlisa_edges
    else:
        raise ValueError(tool)
    try:
        status, secs, rss, tail = measured(cmd, args.timeout, cwd=workdir)
    finally:
        if tool == "evmlisa":
            shutil.copytree(tmp, odir)
            shutil.rmtree(tmp, ignore_errors=True)
    if tool == "evmlisa":
        found = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(workdir, name)) for f in fs
                 if f == "results.json"]
        out = found[0] if found else None
    if status == "crash" and "not a valid Solidity contract" in tail:
        status = "rejected"
    rec = {"status": status, "seconds": secs, "max_rss_mb": rss}
    if tool == "evmlisa":
        rec["config"] = {"stack_size": getattr(args, "lisa_stack_size", 0) or 32, "stack_set_size": getattr(args, "lisa_stack_set_size", 0) or 8}
    if status == "ok":
        if out and os.path.exists(out):
            try:
                edges, states, extra = adapter(out)
                rec.update(edges=edges, states=states, extra=extra, raw=os.path.relpath(out, os.path.abspath(args.out)))
            except Exception as e:                     # unreadable output
                rec.update(status="no_output", error=f"{type(e).__name__}: {e}")
        else:
            rec["status"] = "no_output"
    if rec["status"] != "ok":
        rec["log_tail"] = tail[-600:]
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tools", default="backward,stack,stackset,ethersolve")
    ap.add_argument("--ethersolve-jar", default=os.environ.get("ETHERSOLVE_JAR", ""))
    ap.add_argument("--evmlisa-jar", default=os.environ.get("EVMLISA_JAR", ""))
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--k", type=int, default=16)
    ap.add_argument("--lisa-stack-size", type=int, default=0, help="EVM-LiSA --stack-size (default: its own, 32)")
    ap.add_argument("--lisa-stack-set-size", type=int, default=0,
                    help="EVM-LiSA --stack-set-size (default: its own, 8)")
    ap.add_argument("--label", default="", help="suffix for the output file, e.g. k4")
    ap.add_argument("--jobs", type=int, default=1,
                    help="contracts analysed in parallel (1 gives the cleanest timings)")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    stripped = os.path.join(args.out, "_stripped")
    os.makedirs(stripped, exist_ok=True)
    files = sorted(f for f in os.listdir(args.in_dir) if f.endswith((".hex", ".txt")))
    for f in files:
        name = f.rsplit(".", 1)[0]
        p = os.path.join(stripped, f"{name}.hex")
        if not os.path.exists(p):
            code = strip_solc_metadata(load_bytecode(open(os.path.join(args.in_dir, f)).read()))
            open(p, "w").write(code.hex())
    for tool in [t.strip() for t in args.tools.split(",") if t.strip()]:
        if tool == "ethersolve" and not os.path.exists(args.ethersolve_jar):
            print(f"skip ethersolve: jar not found ({args.ethersolve_jar!r})")
            continue
        if tool == "evmlisa" and not os.path.exists(args.evmlisa_jar):
            print(f"skip evmlisa: jar not found ({args.evmlisa_jar!r})")
            continue
        label = tool + (f"_{args.label}" if args.label else "")
        path = os.path.join(args.out, f"{label}.json")
        res = json.load(open(path)) if os.path.exists(path) else {}
        t0 = time.time()
        todo = [f.rsplit(".", 1)[0] for f in files if f.rsplit(".", 1)[0] not in res]
        from concurrent.futures import ThreadPoolExecutor, as_completed
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            futs = {pool.submit(run_one, tool, name, os.path.join(stripped, f"{name}.hex"),
                                os.path.join(args.out, "raw", label), args): name for name in todo}
            for k, fut in enumerate(as_completed(futs)):
                res[futs[fut]] = fut.result()
                if (k + 1) % 25 == 0:
                    json.dump(res, open(path, "w"))
                    print(f"  {label}: {k + 1}/{len(todo)} ({time.time() - t0:.0f}s)", flush=True)
        json.dump(res, open(path, "w"))
        st = {}
        for r in res.values():
            st[r["status"]] = st.get(r["status"], 0) + 1
        print(f"{label}: {len(res)} contracts {st} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
