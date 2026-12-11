"""
Phase 3 outcomes (PROTOCOL.md, Amendment 2, A2.5): descriptive tables per
corpus and tool. No hypothesis tests.

    python -m phase3.evaluate --results phase3_results --out phase3_results/report

Expects, under --results:
  handbuilt/spec.json, tools/handbuilt/<tool>.json
  tools/<corpus>/<tool>.json, reference/<corpus>.json, dynamic/<corpus>.json
for corpus in legacy, modern_off, modern_opt, modern_ir, deployed (missing
ones are skipped).

Precision and recall against the reference are pooled over the contracts
where the reference is usable AND the tool returned a CFG; the same numbers
on the common subset (reference usable and every tool succeeded) make the
tools comparable. Observed-edge coverage likewise. Writes report.md and
report.json.

A post hoc diagnostic (PROTOCOL.md, Amendment 2, O1) splits observed-edge
coverage by whether the bytecode contains an opcode that EtherSolve does not
decode; it reads the stripped bytecode from tools/<corpus>/_stripped/ and is
left out when that folder is missing.
"""
import argparse
import json
import os
import statistics
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from evm_cfg_plus import disassemble  # noqa: E402

CORPORA = ["legacy", "modern_off", "modern_opt", "modern_ir", "deployed", "paris_off", "paris_opt", "paris_ir"]
# The tools of Amendment 2. Only these define the common subset, so the
# Amendment 3 variants (A3.A) cannot change the primary results.
AMENDMENT2_TOOLS = ["backward", "stack", "stackset", "stackset_k4", "stackset_k64", "ethersolve", "evmlisa"]
LISA_VARIANTS = ["evmlisa_l16", "evmlisa_l64", "evmlisa_h64_l20"]
TOOL_ORDER = AMENDMENT2_TOOLS + LISA_VARIANTS
LISA_STATS = ["total_jumps", "resolved_jumps", "unsound_jumps", "maybe_unsound_jumps",
              "definitely_unreachable_jumps", "maybe_unreachable_jumps"]


def load(path):
    return json.load(open(path)) if os.path.exists(path) else None


def pct(a, b):
    return round(100.0 * a / b, 1) if b else None


def q(xs, p):
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))], 3)


def tools_in(folder):
    if not os.path.isdir(folder):
        return []
    have = [f[:-5] for f in os.listdir(folder) if f.endswith(".json")]
    return [t for t in TOOL_ORDER if t in have] + sorted(t for t in have if t not in TOOL_ORDER)


BOOT_N = 10000


def bootstrap_ci(hits, tots, seed_text):
    """A3.D: 95% percentile interval for pooled recall, resampling contracts
    with replacement (10,000 resamples; seed = CRC-32 of seed_text)."""
    if not tots or not sum(tots):
        return None
    h, t = np.asarray(hits, float), np.asarray(tots, float)
    rng = np.random.RandomState(zlib.crc32(seed_text.encode()))
    idx = rng.randint(0, len(t), size=(BOOT_N, len(t)))
    th = t[idx].sum(axis=1)
    r = h[idx].sum(axis=1)[th > 0] / th[th > 0]
    lo, hi = np.percentile(r, [2.5, 97.5])
    return [round(100 * lo, 1), round(100 * hi, 1)]


def score_corpus(corpus, res):
    tdir = os.path.join(res, "tools", corpus)
    tools = tools_in(tdir)
    if not tools:
        return None
    runs = {t: load(os.path.join(tdir, f"{t}.json")) for t in tools}
    ref = load(os.path.join(res, "reference", f"{corpus}.json")) or {}
    dyn = load(os.path.join(res, "dynamic", f"{corpus}.json")) or {}
    contracts = sorted(set().union(*[set(r) for r in runs.values()]))
    usable = {c for c in contracts if ref.get(c, {}).get("usable")}
    primary = [t for t in tools if t in AMENDMENT2_TOOLS]
    common = {c for c in usable if all(runs[t].get(c, {}).get("status") == "ok" for t in primary)}
    common_dyn = {c for c in contracts if c in dyn and all(runs[t].get(c, {}).get("status") == "ok" for t in primary)}
    # A3.C: the contract with the most reference edges, chosen from the reference alone.
    largest = min(usable, key=lambda c: (-len(ref[c]["edges"]), c)) if usable else None
    out = {"contracts": len(contracts), "reference_usable": len(usable), "common_subset": len(common),
           "common_subset_tools": primary, "largest_contract": largest,
           "largest_contract_reference_edges": len(ref[largest]["edges"]) if largest else 0,
           "reference_excluded": {}, "tools": {}}
    for c in contracts:
        r = ref.get(c)
        if r and not r.get("usable"):
            why = "cap" if r["capped"] else "top_target" if r["top_target"] else "undefined_opcode"
            out["reference_excluded"][why] = out["reference_excluded"].get(why, 0) + 1
    for t in tools:
        run = runs[t]
        st = {}
        for c in contracts:
            s = run.get(c, {}).get("status", "missing")
            st[s] = st.get(s, 0) + 1
        ok = [c for c in contracts if run.get(c, {}).get("status") == "ok"]

        def pr(subset, name):
            # A variant of Amendment 3 may fail on a contract of the common subset; it is scored on the rest.
            subset = [c for c in subset if run.get(c, {}).get("status") == "ok"]
            em = conf = refn = missed = 0
            conf_x = refn_x = 0
            per, hits, tots = [], [], []
            for c in subset:
                E = {tuple(e) for e in run[c]["edges"]}
                R = {tuple(e) for e in ref[c]["edges"]}
                em += len(E)
                conf += len(E & R)
                refn += len(R)
                missed += bool(R - E)
                hits.append(len(E & R))
                tots.append(len(R))
                if R:
                    per.append(len(E & R) / len(R))
                if c != largest:
                    conf_x += len(E & R)
                    refn_x += len(R)
            return {"contracts": len(subset), "emitted": em, "reference_edges": refn,
                    "precision_%": pct(conf, em), "recall_%": pct(conf, refn), "contracts_with_missed_edge": missed,
                    "macro_recall_%": round(100 * sum(per) / len(per), 1) if per else None,
                    "recall_without_largest_%": pct(conf_x, refn_x),
                    "recall_bootstrap_95_%": bootstrap_ci(hits, tots, f"{corpus}|{t}|{name}")}

        def cov(subset):
            subset = [c for c in subset if run.get(c, {}).get("status") == "ok"]
            obs = hit = miss_c = 0
            for c in subset:
                O = {tuple(e) for e in dyn[c]["edges"]}
                E = {tuple(e) for e in run[c]["edges"]}
                obs += len(O)
                hit += len(O & E)
                miss_c += bool(O - E)
            return {"contracts": len(subset), "observed_edges": obs, "coverage_%": pct(hit, obs),
                    "contracts_missing_an_observed_edge": miss_c}

        states = {}
        for c in ok:
            for s in run[c].get("states", {}).values():
                states[s] = states.get(s, 0) + 1
        secs = [run[c]["seconds"] for c in contracts if c in run and run[c]["status"] in ("ok", "no_output")]
        mem = [run[c]["max_rss_mb"] for c in contracts if c in run and run[c]["status"] in ("ok", "no_output")]
        lisa = {}
        if t.startswith("evmlisa"):
            for k in LISA_STATS:
                lisa[k] = sum(run[c].get("extra", {}).get("statistics", {}).get(k, 0) for c in ok)
            # Records from before Amendment 3 carry no config: they used EVM-LiSA's defaults.
            cfgs = {json.dumps(run[c].get("config") or {"stack_set_size": 8, "stack_size": 32}, sort_keys=True)
                    for c in contracts if c in run}
            lisa["config"] = sorted(cfgs)
        out["tools"][t] = {
            "status": st,
            "evmlisa_statistics": lisa,
            "reference_all_ok": pr([c for c in ok if c in usable], "all"),
            "reference_common": pr(sorted(common), "common"),
            "dynamic_all_ok": cov([c for c in ok if c in dyn]),
            "dynamic_common": cov(sorted(common_dyn)),
            "jump_site_states": states,
            "seconds_median": q(secs, 0.5), "seconds_p95": q(secs, 0.95),
            "max_rss_mb_median": q(mem, 0.5), "max_rss_mb_p95": q(mem, 0.95),
        }
    return out


# Opcodes missing from EtherSolve's opcode table (BytecodeParser, commit 59fe4412),
# which decodes them as invalid instructions that end a block.
NOT_IN_ETHERSOLVE = {0x1E: "CLZ", 0x48: "BASEFEE", 0x49: "BLOBHASH", 0x4A: "BLOBBASEFEE",
                     0x5C: "TLOAD", 0x5D: "TSTORE", 0x5E: "MCOPY", 0x5F: "PUSH0"}


def opcode_split(corpus, res):
    """Post hoc diagnostic O1: observed-edge coverage per tool, split by whether
    the bytecode contains an opcode EtherSolve does not decode. Contracts where
    every tool returned a CFG and a trace exists."""
    sdir = os.path.join(res, "tools", corpus, "_stripped")
    dyn = load(os.path.join(res, "dynamic", f"{corpus}.json")) or {}
    tdir = os.path.join(res, "tools", corpus)
    tools = tools_in(tdir)
    if not os.path.isdir(sdir) or not dyn or not tools:
        return None
    tools = [t for t in tools if t in AMENDMENT2_TOOLS]
    runs = {t: load(os.path.join(tdir, f"{t}.json")) for t in tools}
    groups = {"with": [], "without": []}
    for c in sorted(dyn):
        p = os.path.join(sdir, f"{c}.hex")
        if not os.path.exists(p) or not all(runs[t].get(c, {}).get("status") == "ok" for t in tools):
            continue
        code = bytes.fromhex(open(p).read().strip())
        new = any(code[i.pc] in NOT_IN_ETHERSOLVE for i in disassemble(code))
        groups["with" if new else "without"].append(c)
    out = {}
    for g, cs in groups.items():
        obs = sum(len(dyn[c]["edges"]) for c in cs)
        out[g] = {"contracts": len(cs), "observed_edges": obs, "coverage_%": {
            t: pct(sum(len({tuple(e) for e in dyn[c]["edges"]} & {tuple(e) for e in runs[t][c]["edges"]})
                       for c in cs), obs) for t in tools}}
    return out


def paris_paired(res):
    """A3.B: per mode and tool, Cancun versus Paris on the same contracts.
    Recall: contracts whose reference is usable under both targets and whose
    tool returned a CFG under both. Coverage: contracts traced and analysed
    under both."""
    out = {}
    for m in ("off", "opt", "ir"):
        a, b = f"modern_{m}", f"paris_{m}"
        ta, tb = tools_in(os.path.join(res, "tools", a)), tools_in(os.path.join(res, "tools", b))
        ra, rb = load(os.path.join(res, "reference", f"{a}.json")), load(os.path.join(res, "reference", f"{b}.json"))
        da, db = load(os.path.join(res, "dynamic", f"{a}.json")), load(os.path.join(res, "dynamic", f"{b}.json"))
        if not (ta and tb and ra and rb):
            continue
        out[m] = {}
        for t in [t for t in ta if t in tb]:
            A, B = load(os.path.join(res, "tools", a, f"{t}.json")), load(os.path.join(res, "tools", b, f"{t}.json"))
            both = [c for c in sorted(set(A) & set(B)) if A[c]["status"] == "ok" and B[c]["status"] == "ok"]
            rec_c = [c for c in both if ra.get(c, {}).get("usable") and rb.get(c, {}).get("usable")]
            cov_c = [c for c in both if da and db and c in da and c in db]

            def recall(run, ref, cs):
                hit = tot = 0
                for c in cs:
                    R = {tuple(e) for e in ref[c]["edges"]}
                    hit += len(R & {tuple(e) for e in run[c]["edges"]})
                    tot += len(R)
                return pct(hit, tot)

            def coverage(run, dyn, cs):
                hit = tot = 0
                for c in cs:
                    O = {tuple(e) for e in dyn[c]["edges"]}
                    hit += len(O & {tuple(e) for e in run[c]["edges"]})
                    tot += len(O)
                return pct(hit, tot)
            out[m][t] = {"recall_contracts": len(rec_c), "recall_cancun_%": recall(A, ra, rec_c),
                         "recall_paris_%": recall(B, rb, rec_c), "coverage_contracts": len(cov_c),
                         "coverage_cancun_%": coverage(A, da, cov_c), "coverage_paris_%": coverage(B, db, cov_c),
                         "status_cancun": dict(sorted({s: sum(1 for v in A.values() if v["status"] == s)
                                                       for s in {v["status"] for v in A.values()}}.items())),
                         "status_paris": dict(sorted({s: sum(1 for v in B.values() if v["status"] == s)
                                                      for s in {v["status"] for v in B.values()}}.items()))}
    return out


def score_handbuilt(res):
    spec = load(os.path.join(res, "handbuilt", "spec.json"))
    tdir = os.path.join(res, "tools", "handbuilt")
    if not spec or not os.path.isdir(tdir):
        return None
    out = {}
    for t in tools_in(tdir):
        run = load(os.path.join(tdir, f"{t}.json"))
        em = conf = truth_n = exact = 0
        em_x = conf_x = exact_x = 0      # stricter scoring (PROTOCOL.md, clarification C1)
        bad = {"invalid": 0, "unreachable": 0}
        dd = {"edges_emitted": 0, "states": {}}
        failed, inexact, inexact_x = [], [], []
        for s in spec:
            r = run.get(s["id"], {})
            if r.get("status") != "ok":
                failed.append(f"{s['id']}:{r.get('status', 'missing')}")
                continue
            kinds = {int(k): v for k, v in s["sites"].items()}
            static = {k for k, v in kinds.items() if v == "static"}
            T = {tuple(e) for e in s["edges"]}
            E = {tuple(e) for e in r["edges"]}
            Es = {e for e in E if e[0] in static}
            # C1: edges from invalid-target and unreachable sites count as wrong in
            # precision and exactness too; data-dependent sites stay out.
            scored = {k for k, v in kinds.items() if v in ("static", "invalid", "unreachable")}
            Ex = {e for e in E if e[0] in scored}
            em_x += len(Ex)
            conf_x += len(Ex & T)
            exact_x += (Ex == T)
            if Ex != T:
                inexact_x.append(s["id"])
            em += len(Es)
            conf += len(Es & T)
            truth_n += len(T)
            exact += (Es == T)
            if Es != T:
                inexact.append(s["id"])
            for e in E - Es:
                k = kinds.get(e[0])
                if k in bad:
                    bad[k] += 1
                elif k == "data_dependent":
                    dd["edges_emitted"] += 1
            for pc, k in kinds.items():
                if k == "data_dependent" and str(pc) in r.get("states", {}):
                    st = r["states"][str(pc)]
                    dd["states"][st] = dd["states"].get(st, 0) + 1
        out[t] = {"programs_ok": len(spec) - len(failed), "failed": failed,
                  "programs_exact_on_static_sites": exact, "programs_not_exact": inexact,
                  "static_precision_%": pct(conf, em), "static_recall_%": pct(conf, truth_n),
                  "strict_precision_%": pct(conf_x, em_x), "programs_exact_strict": exact_x,
                  "programs_not_exact_strict": inexact_x,
                  "edges_from_invalid_target_sites": bad["invalid"],
                  "edges_from_unreachable_sites": bad["unreachable"],
                  "data_dependent_sites": dd}
    return out


def fmt(x):
    return "—" if x is None else str(x)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    report = {"handbuilt": score_handbuilt(args.results)}
    for c in CORPORA:
        report[c] = score_corpus(c, args.results)
    report["diagnostic_O1"] = {c: opcode_split(c, args.results) for c in CORPORA}
    report["A3B_paris_paired"] = paris_paired(args.results)
    json.dump(report, open(os.path.join(args.out, "report.json"), "w"), indent=1)
    L = ["# Phase 3 results (RQ2, RQ3)", "",
         "Descriptive; see PROTOCOL.md, Amendment 2. Sections marked A3 are the post hoc sensitivity "
         "analyses of Amendment 3. The common subset is defined by the tools of Amendment 2 only.", ""]
    hb = report["handbuilt"]
    if hb:
        L += ["## Hand-built programs (30)", "",
              "| Tool | Programs analysed | Exact on static sites | Static precision % | Static recall % | "
              "Edges from invalid-target sites | Edges from unreachable sites | Failed |", "|" + "---|" * 8]
        for t, r in hb.items():
            L.append(f"| {t} | {r['programs_ok']} | {r['programs_exact_on_static_sites']} | {fmt(r['static_precision_%'])} | "
                     f"{fmt(r['static_recall_%'])} | {r['edges_from_invalid_target_sites']} | "
                     f"{r['edges_from_unreachable_sites']} | {', '.join(r['failed']) or '—'} |")
        L.append("")
    for c in CORPORA:
        r = report[c]
        if not r:
            continue
        L += [f"## {c}: {r['contracts']} contracts; reference usable for {r['reference_usable']} "
              f"(excluded: {r['reference_excluded'] or 'none'}); common subset {r['common_subset']}", "",
              "| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | "
              "Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |",
              "|" + "---|" * 9]
        for t, v in r["tools"].items():
            ra, rc, da, dc = v["reference_all_ok"], v["reference_common"], v["dynamic_all_ok"], v["dynamic_common"]
            L.append(f"| {t} | {v['status']} | {fmt(ra['precision_%'])} / {fmt(rc['precision_%'])} | "
                     f"{fmt(ra['recall_%'])} / {fmt(rc['recall_%'])} | {rc['contracts_with_missed_edge']} | "
                     f"{fmt(da['coverage_%'])} / {fmt(dc['coverage_%'])} | {v['jump_site_states'] or '—'} | "
                     f"{fmt(v['seconds_median'])} / {fmt(v['seconds_p95'])} | {fmt(v['max_rss_mb_median'])} / {fmt(v['max_rss_mb_p95'])} |")
        L.append("")
    A3A = [(c, t, report[c]["tools"][t]) for c in CORPORA if report[c] for t in report[c]["tools"]
           if t.startswith("evmlisa") and any(x in report[c]["tools"] for x in LISA_VARIANTS)]
    if A3A:
        L += ["## A3.A EVM-LiSA configurations (post hoc)", "",
              "Same rows as the corpus tables, with EVM-LiSA's own jump counts summed over contracts it analysed. "
              "Common: the common subset of Amendment 2, less contracts where this configuration failed.", "",
              "| Corpus | Configuration | Status | Precision % (all / common) | Recall % (all / common) | "
              "Common n | Coverage % (all / common) | Jumps: total / resolved / unsound / maybe unsound / "
              "definitely unreachable / maybe unreachable | Time s (median / p95) | Max RSS MB (median / p95) |",
              "|" + "---|" * 10]
        for c, t, v in A3A:
            ra, rc, da, dc, s = (v["reference_all_ok"], v["reference_common"], v["dynamic_all_ok"],
                                 v["dynamic_common"], v["evmlisa_statistics"])
            cfg = "; ".join(s.get("config", [])).replace('"', "")
            L.append(f"| {c} | {t} ({cfg}) | {v['status']} | {fmt(ra['precision_%'])} / {fmt(rc['precision_%'])} | "
                     f"{fmt(ra['recall_%'])} / {fmt(rc['recall_%'])} | {rc['contracts']} | "
                     f"{fmt(da['coverage_%'])} / {fmt(dc['coverage_%'])} | "
                     + " / ".join(str(s.get(k, 0)) for k in LISA_STATS)
                     + f" | {fmt(v['seconds_median'])} / {fmt(v['seconds_p95'])} | "
                     f"{fmt(v['max_rss_mb_median'])} / {fmt(v['max_rss_mb_p95'])} |")
        L.append("")
    P = report["A3B_paris_paired"]
    if P:
        L += ["## A3.B Cancun versus Paris, same contracts (post hoc; EVM-target compatibility sensitivity)", "",
              "Recall: contracts whose reference is usable under both targets and whose tool returned a CFG under both. "
              "Coverage: contracts traced and analysed under both.", "",
              "| Mode | Tool | Status Cancun | Status Paris | Recall n | Recall % Cancun / Paris | "
              "Coverage n | Coverage % Cancun / Paris |", "|" + "---|" * 8]
        for m, tv in P.items():
            for t, v in tv.items():
                L.append(f"| {m} | {t} | {v['status_cancun']} | {v['status_paris']} | {v['recall_contracts']} | "
                         f"{fmt(v['recall_cancun_%'])} / {fmt(v['recall_paris_%'])} | {v['coverage_contracts']} | "
                         f"{fmt(v['coverage_cancun_%'])} / {fmt(v['coverage_paris_%'])} |")
        L.append("")
    def ci(x):
        b = x.get("recall_bootstrap_95_%")
        return f"[{b[0]}, {b[1]}]" if b else "—"
    if hb:
        L += ["## Hand-built programs: stricter scoring (clarification C1)", "",
              "Edges from invalid-target and unreachable sites count as wrong in precision and exactness; "
              "data-dependent sites stay out. The static-site columns above are the protocol's primary metric.", "",
              "| Tool | Precision %, static sites | Precision %, strict | Exact, static sites | Exact, strict | "
              "Not exact, strict |", "|---|---|---|---|---|---|"]
        for t, r in hb.items():
            L.append(f"| {t} | {fmt(r['static_precision_%'])} | {fmt(r['strict_precision_%'])} | "
                     f"{r['programs_exact_on_static_sites']}/{r['programs_ok']} | "
                     f"{r['programs_exact_strict']}/{r['programs_ok']} | {', '.join(r['programs_not_exact_strict']) or '—'} |")
        L.append("")
    if hb and any(t in hb for t in LISA_VARIANTS + ["stackset_k4", "stackset_k64"]):
        L += ["## A3.D Hand-built programs: programs whose static-site edges are not exact, per configuration (post hoc)", "",
              "| Tool | Programs analysed | Exact | Not exact |", "|---|---|---|---|"]
        for t, r in hb.items():
            L.append(f"| {t} | {r['programs_ok']} | {r['programs_exact_on_static_sites']} | "
                     f"{', '.join(r['programs_not_exact']) or '—'} |")
        L.append("")
    C3 = [c for c in CORPORA if report[c] and report[c]["largest_contract"]]
    if C3:
        L += ["## A3.C Recall: pooled (primary), macro-averaged, and pooled without the largest contract (post hoc)", "",
              "The largest contract has the most reference edges (chosen from the reference alone). "
              "Each cell: all / common.", "",
              "| Corpus | Largest contract (reference edges of all usable) | Tool | Pooled % | "
              "Pooled 95% bootstrap interval (A3.D) | Macro % | Pooled without largest % |", "|" + "---|" * 7]
        for c in C3:
            r = report[c]
            tot = sum(len(v["edges"]) for v in (load(os.path.join(args.results, "reference", f"{c}.json")) or {}).values()
                      if v.get("usable"))
            for t, v in r["tools"].items():
                ra, rc = v["reference_all_ok"], v["reference_common"]
                L.append(f"| {c} | {r['largest_contract']} ({r['largest_contract_reference_edges']} of {tot}) | {t} | "
                         f"{fmt(ra['recall_%'])} / {fmt(rc['recall_%'])} | {ci(ra)} / {ci(rc)} | "
                         f"{fmt(ra['macro_recall_%'])} / "
                         f"{fmt(rc['macro_recall_%'])} | {fmt(ra['recall_without_largest_%'])} / "
                         f"{fmt(rc['recall_without_largest_%'])} |")
        L.append("")
    O1 = {c: v for c, v in report["diagnostic_O1"].items() if v}
    if O1:
        L += ["## Post hoc diagnostic O1: observed-edge coverage by whether the bytecode uses an opcode "
              "EtherSolve does not decode", "",
              "Opcodes: " + ", ".join(NOT_IN_ETHERSOLVE.values()) + ". Contracts where every tool returned a CFG.", ""]
        tools = []
        for v in O1.values():
            for g in v.values():
                tools += [t for t in g["coverage_%"] if t not in tools]
        tools.sort(key=lambda t: TOOL_ORDER.index(t) if t in TOOL_ORDER else len(TOOL_ORDER))
        L += ["| Corpus | Uses such an opcode | Contracts | Observed edges | " + " | ".join(tools) + " |",
              "|" + "---|" * (4 + len(tools))]
        for c, v in O1.items():
            for g in ("without", "with"):
                r = v[g]
                if not r["contracts"]:
                    continue
                L.append(f"| {c} | {'yes' if g == 'with' else 'no'} | {r['contracts']} | {r['observed_edges']} | "
                         + " | ".join(fmt(r["coverage_%"].get(t)) for t in tools) + " |")
        L.append("")
    open(os.path.join(args.out, "report.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
