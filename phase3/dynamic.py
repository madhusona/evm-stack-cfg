"""
Dynamic traces in py-evm (PROTOCOL.md, Amendment 2, A2.3): observed jump edges.

For one runtime bytecode, runs the calls of the protocol and records every
executed JUMP and every taken JUMPI of that code as a (pc, destination) pair.
These edges give observed-edge coverage only; they say nothing about
precision (an edge never executed is not thereby wrong).

    python -m phase3.dynamic --in-dir DIR --out FILE.json [--calls 20] [--sequence 50]
"""
import argparse
import json
import os
import random
import sys
import time
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from evm_cfg_plus import disassemble, load_bytecode  # noqa: E402

TARGET = bytes.fromhex("1111111111111111111111111111111111111111")
SENDER = bytes.fromhex("2222222222222222222222222222222222222222")
GAS = 10_000_000
WORDS = [0, 1, 2, 3, 10, 100, 2 ** 160 - 1, 2 ** 256 - 1]


def seed_of(*parts):
    return zlib.crc32("|".join(str(p) for p in parts).encode()) & 0xFFFFFFFF


def selectors(code: bytes):
    """PUSH4 constants that the dispatcher compares with EQ."""
    ins = disassemble(code)
    out = []
    for k, i in enumerate(ins):
        if i.name == "PUSH4" and any(n.name == "EQ" for n in ins[k + 1:k + 3]):
            s = i.imm.hex()
            if s not in out:
                out.append(s)
    return out


def calldata(rng, selector_hex):
    words = []
    for _ in range(4):
        w = rng.choice(WORDS + ["uniform"])
        words.append(rng.getrandbits(256) if w == "uniform" else w)
    return bytes.fromhex(selector_hex) + b"".join(w.to_bytes(32, "big") for w in words)


def _require_pyevm():
    try:
        import eth
        from eth.vm.forks import cancun  # noqa: F401
    except ImportError:
        raise SystemExit("py-evm with the Cancun fork is needed: pip install -r requirements-phase3.txt "
                         "(py-evm==0.12.1b1)")
    if getattr(eth, "__version__", "") != "0.12.1b1":
        print(f"note: py-evm {getattr(eth, '__version__', '?')} installed; the protocol pins 0.12.1b1", file=sys.stderr)


def _machine(code: bytes):
    _require_pyevm()
    from eth import constants
    from eth.chains.base import MiningChain
    from eth.db.atomic import AtomicDB
    from eth.vm.forks.cancun import CancunVM
    from eth.vm.forks.cancun.computation import CancunComputation

    edges = set()
    jump, jumpi = CancunComputation.opcodes[0x56], CancunComputation.opcodes[0x57]

    def wrap(op, conditional):
        def traced(computation):
            mine = computation.msg.code_address == TARGET
            pc = computation.code.program_counter - 1
            op(computation)
            if mine:
                after = computation.code.program_counter
                if not conditional or after != pc + 1:
                    edges.add((pc, after))
        return traced

    class Traced(CancunComputation):
        opcodes = dict(CancunComputation.opcodes)

    Traced.opcodes[0x56] = wrap(jump, False)
    Traced.opcodes[0x57] = wrap(jumpi, True)
    chain_cls = MiningChain.configure(__name__="Phase3Chain", vm_configuration=((0, CancunVM),), chain_id=1)
    params = {"difficulty": 0, "gas_limit": 30_000_000, "timestamp": 1_700_000_000, "extra_data": b"",
              "base_fee_per_gas": 1, "coinbase": constants.ZERO_ADDRESS}
    genesis = {TARGET: {"balance": 10 ** 20, "nonce": 1, "code": code, "storage": {}},
               SENDER: {"balance": 10 ** 24, "nonce": 0, "code": b"", "storage": {}}}
    chain = chain_cls.from_genesis(AtomicDB(), params, genesis)
    return chain.get_vm().state, Traced, edges


def run(code: bytes, name: str, calls_per_selector: int = 20, sequence: int = 50, inputs=None):
    """Returns (sorted observed edges, info). `inputs` (list of call-data
    bytes) replaces the generated calls, for the hand-built programs."""
    from eth.vm.forks.cancun.transaction_context import CancunTransactionContext
    from eth.vm.message import Message
    state, Traced, edges = _machine(code)
    ctx = CancunTransactionContext(gas_price=1, origin=SENDER)
    info = {"calls": 0, "errors": 0}

    def call(data, value, keep):
        snap = None if keep else state.snapshot()
        msg = Message(gas=GAS, to=TARGET, sender=SENDER, value=value, data=data, code=code)
        try:
            comp = Traced.apply_message(state, msg, ctx)
            info["errors"] += int(comp.is_error)
        except Exception:                       # py-evm internal failure: counted, path ends
            info["errors"] += 1
        info["calls"] += 1
        if snap is not None:
            state.revert(snap)

    if inputs is not None:
        for d in inputs:
            call(d, 0, keep=False)
    else:
        sels = selectors(code)
        info["selectors"] = len(sels)
        plan = []
        for s in sels + ["ffffffff"]:
            for k in range(calls_per_selector if s != "ffffffff" else 1):
                rng = random.Random(seed_of("dyn", name, s, k))
                plan.append((calldata(rng, s), rng.choice([0, 10 ** 18])))
        call(b"", 0, keep=False)
        for d, v in plan:
            call(d, v, keep=False)
        rng = random.Random(seed_of("dyn-seq", name))
        for _ in range(sequence if plan else 0):
            d, v = rng.choice(plan)
            call(d, v, keep=True)
    return sorted(edges), info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--calls", type=int, default=20)
    ap.add_argument("--sequence", type=int, default=50)
    args = ap.parse_args()
    out = {}
    if os.path.exists(args.out):
        out = json.load(open(args.out))
    files = sorted(f for f in os.listdir(args.in_dir) if f.endswith((".hex", ".txt")))
    t0 = time.time()
    for k, f in enumerate(files):
        name = f.rsplit(".", 1)[0]
        if name in out:
            continue
        code = load_bytecode(open(os.path.join(args.in_dir, f)).read())
        t = time.time()
        edges, info = run(code, name, args.calls, args.sequence)
        out[name] = {"edges": edges, **info, "seconds": round(time.time() - t, 2)}
        if (k + 1) % 20 == 0:
            json.dump(out, open(args.out, "w"))
            print(f"  {k + 1}/{len(files)} ({time.time() - t0:.0f}s)", flush=True)
    json.dump(out, open(args.out, "w"))
    print(f"wrote {args.out}: {len(out)} contracts, {sum(len(v['edges']) for v in out.values())} observed edges")


if __name__ == "__main__":
    main()
