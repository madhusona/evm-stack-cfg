# Phase 3 results (RQ2, RQ3)

Descriptive; see PROTOCOL.md, Amendment 2.

## Hand-built programs (30)

| Tool | Programs analysed | Exact on static sites | Static precision % | Static recall % | Edges from invalid-target sites | Edges from unreachable sites | Failed |
|---|---|---|---|---|---|---|---|
| backward | 30 | 13 | 100.0 | 52.1 | 0 | 2 | — |
| stack | 30 | 26 | 100.0 | 57.4 | 0 | 0 | — |
| stackset | 30 | 29 | 100.0 | 98.9 | 0 | 0 | — |
| ethersolve | 28 | 26 | 100.0 | 97.8 | 1 | 0 | p01:crash, p19:crash |
| evmlisa | 30 | 27 | 100.0 | 80.9 | 1 | 1 | — |

## legacy: 273 contracts; reference usable for 224 (excluded: {'cap': 49}); common subset 224

| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|
| backward | {'ok': 273} | 100.0 / 100.0 | 81.6 / 81.6 | 224 | 83.8 / 83.8 | {'resolved': 2358, 'unresolved': 485} | 0.061 / 0.062 | 15.6 / 16.1 |
| stack | {'ok': 273} | 100.0 / 100.0 | 100.0 / 100.0 | 0 | 100.0 / 100.0 | {'resolved': 2843} | 0.061 / 0.063 | 16.1 / 16.2 |
| stackset | {'ok': 273} | 100.0 / 100.0 | 100.0 / 100.0 | 0 | 100.0 / 100.0 | {'resolved': 2843} | 0.061 / 0.062 | 16.4 / 16.4 |
| ethersolve | {'ok': 273} | 100.0 / 100.0 | 100.0 / 100.0 | 0 | 100.0 / 100.0 | — | 0.243 / 0.302 | 62.9 / 67.5 |
| evmlisa | {'ok': 273} | 100.0 / 100.0 | 100.0 / 100.0 | 0 | 100.0 / 100.0 | — | 0.887 / 1.109 | 131.7 / 142.7 |

## modern_off: 100 contracts; reference usable for 62 (excluded: {'cap': 33, 'top_target': 5}); common subset 62

| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|
| backward | {'ok': 100} | 99.7 / 99.7 | 62.4 / 62.4 | 62 | 62.8 / 62.8 | {'resolved': 16167, 'unresolved': 5633} | 0.081 / 0.141 | 25.4 / 35.0 |
| stack | {'ok': 100} | 100.0 / 100.0 | 55.1 / 55.1 | 48 | 62.5 / 62.5 | {'resolved': 11561, 'not_reached': 9922, 'partially_resolved': 287, 'unresolved': 30} | 0.081 / 0.161 | 35.0 / 35.0 |
| stackset | {'ok': 100} | 91.9 / 91.9 | 94.7 / 94.7 | 23 | 96.7 / 96.7 | {'resolved': 19330, 'not_reached': 1998, 'unresolved': 60, 'partially_resolved': 412} | 0.081 / 0.202 | 35.0 / 35.9 |
| stackset_k4 | {'ok': 100} | 94.2 / 94.2 | 92.6 / 92.6 | 23 | 92.5 / 92.5 | {'resolved': 18794, 'not_reached': 2523, 'unresolved': 74, 'partially_resolved': 409} | 0.081 / 0.162 | 25.6 / 35.2 |
| stackset_k64 | {'ok': 100} | 91.9 / 91.9 | 94.7 / 94.7 | 23 | 96.7 / 96.7 | {'resolved': 19332, 'not_reached': 1998, 'unresolved': 60, 'partially_resolved': 410} | 0.081 / 0.202 | 25.2 / 35.1 |
| ethersolve | {'ok': 100} | 100.0 / 100.0 | 6.6 / 6.6 | 62 | 9.4 / 9.4 | — | 0.282 / 0.343 | 68.4 / 90.6 |
| evmlisa | {'ok': 100} | 95.4 / 95.4 | 83.8 / 83.8 | 36 | 85.8 / 85.8 | — | 1.373 / 4.798 | 269.7 / 333.1 |

## modern_opt: 100 contracts; reference usable for 62 (excluded: {'cap': 33, 'top_target': 5}); common subset 62

| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|
| backward | {'ok': 100} | 99.9 / 99.9 | 72.2 / 72.2 | 62 | 73.5 / 73.5 | {'resolved': 9272, 'unresolved': 1840} | 0.061 / 0.102 | 21.1 / 27.0 |
| stack | {'ok': 100} | 100.0 / 100.0 | 59.8 / 59.8 | 39 | 67.8 / 67.8 | {'resolved': 6578, 'not_reached': 4373, 'partially_resolved': 142, 'unresolved': 19} | 0.061 / 0.102 | 27.0 / 27.1 |
| stackset | {'ok': 100} | 94.7 / 94.7 | 98.5 / 98.5 | 5 | 99.2 / 99.2 | {'resolved': 10619, 'not_reached': 296, 'unresolved': 15, 'partially_resolved': 182} | 0.061 / 0.141 | 27.1 / 29.6 |
| stackset_k4 | {'ok': 100} | 96.3 / 96.3 | 94.4 / 94.4 | 8 | 94.6 / 94.6 | {'resolved': 10129, 'not_reached': 773, 'unresolved': 27, 'partially_resolved': 183} | 0.061 / 0.121 | 20.9 / 26.9 |
| stackset_k64 | {'ok': 100} | 94.7 / 94.7 | 98.5 / 98.5 | 5 | 99.2 / 99.2 | {'resolved': 10619, 'not_reached': 296, 'unresolved': 15, 'partially_resolved': 182} | 0.062 / 0.182 | 21.1 / 27.5 |
| ethersolve | {'ok': 100} | 100.0 / 100.0 | 13.1 / 13.1 | 62 | 17.6 / 17.6 | — | 0.244 / 0.303 | 68.4 / 93.0 |
| evmlisa | {'ok': 100} | 96.3 / 96.3 | 90.4 / 90.4 | 30 | 91.1 / 91.1 | — | 0.968 / 2.259 | 210.0 / 281.8 |

## modern_ir: 100 contracts; reference usable for 53 (excluded: {'cap': 47}); common subset 17

| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|
| backward | {'ok': 100} | 100.0 / 100.0 | 84.8 / 83.0 | 12 | 81.2 / 78.6 | {'resolved': 9013, 'unresolved': 1042} | 0.061 / 0.101 | 20.2 / 25.5 |
| stack | {'ok': 100} | 100.0 / 100.0 | 88.4 / 84.3 | 6 | 82.7 / 80.3 | {'resolved': 7439, 'not_reached': 2448, 'partially_resolved': 167, 'unresolved': 1} | 0.061 / 0.101 | 25.0 / 25.6 |
| stackset | {'ok': 100} | 100.0 / 100.0 | 99.1 / 97.8 | 3 | 98.4 / 97.4 | {'resolved': 9281, 'not_reached': 584, 'partially_resolved': 167, 'unresolved': 23} | 0.061 / 0.121 | 25.6 / 25.8 |
| stackset_k4 | {'ok': 100} | 100.0 / 100.0 | 99.1 / 97.8 | 3 | 96.8 / 95.4 | {'resolved': 9031, 'not_reached': 840, 'partially_resolved': 163, 'unresolved': 21} | 0.061 / 0.121 | 20.2 / 25.8 |
| stackset_k64 | {'ok': 100} | 100.0 / 100.0 | 99.1 / 97.8 | 3 | 98.4 / 97.4 | {'resolved': 9281, 'not_reached': 584, 'partially_resolved': 167, 'unresolved': 23} | 0.062 / 0.142 | 20.0 / 26.1 |
| ethersolve | {'rejected': 58, 'ok': 42} | 100.0 / 100.0 | 2.8 / 2.8 | 17 | 10.7 / 10.7 | — | 0.223 / 0.303 | 65.3 / 78.8 |
| evmlisa | {'ok': 100} | 99.5 / 98.7 | 96.5 / 94.4 | 6 | 94.4 / 92.2 | — | 0.905 / 2.32 | 191.4 / 286.7 |

## deployed: 100 contracts; reference usable for 32 (excluded: {'cap': 68}); common subset 28

| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|
| backward | {'ok': 100} | 100.0 / 100.0 | 66.0 / 64.2 | 28 | 75.9 / 71.8 | {'resolved': 26781, 'unresolved': 4262} | 0.081 / 0.162 | 31.9 / 45.6 |
| stack | {'ok': 100} | 100.0 / 100.0 | 41.7 / 39.3 | 22 | 72.5 / 68.4 | {'resolved': 15295, 'not_reached': 15394, 'partially_resolved': 319, 'unresolved': 35} | 0.081 / 0.182 | 36.3 / 44.4 |
| stackset | {'ok': 100} | 91.5 / 90.6 | 66.9 / 65.3 | 13 | 97.4 / 96.8 | {'resolved': 24524, 'not_reached': 5926, 'partially_resolved': 506, 'unresolved': 87} | 0.081 / 0.242 | 39.1 / 45.0 |
| stackset_k4 | {'ok': 100} | 94.6 / 94.1 | 64.8 / 63.0 | 14 | 93.5 / 92.1 | {'resolved': 23172, 'not_reached': 7308, 'partially_resolved': 487, 'unresolved': 76} | 0.081 / 0.222 | 31.6 / 44.5 |
| stackset_k64 | {'ok': 100} | 91.5 / 90.6 | 66.9 / 65.3 | 13 | 97.5 / 96.8 | {'resolved': 24532, 'not_reached': 5918, 'partially_resolved': 506, 'unresolved': 87} | 0.082 / 0.283 | 31.8 / 44.8 |
| ethersolve | {'ok': 61, 'rejected': 39} | 100.0 / 100.0 | 9.6 / 9.6 | 28 | 29.1 / 29.1 | — | 0.263 / 0.363 | 72.6 / 95.7 |
| evmlisa | {'ok': 100} | 96.6 / 96.2 | 77.5 / 76.1 | 23 | 91.2 / 89.3 | — | 1.329 / 8.166 | 271.2 / 340.5 |

## Post hoc diagnostic O1: observed-edge coverage by whether the bytecode uses an opcode EtherSolve does not decode

Opcodes: CLZ, BASEFEE, BLOBHASH, BLOBBASEFEE, TLOAD, TSTORE, MCOPY, PUSH0. Contracts where every tool returned a CFG.

| Corpus | Uses such an opcode | Contracts | Observed edges | backward | stack | stackset | stackset_k4 | stackset_k64 | ethersolve | evmlisa |
|---|---|---|---|---|---|---|---|---|---|---|
| legacy | no | 273 | 2339 | 83.8 | 100.0 | 100.0 | — | — | 100.0 | 100.0 |
| modern_off | yes | 100 | 14380 | 62.8 | 62.5 | 96.7 | 92.5 | 96.7 | 9.4 | 85.8 |
| modern_opt | yes | 100 | 7317 | 73.5 | 67.8 | 99.2 | 94.6 | 99.2 | 17.6 | 91.1 |
| modern_ir | yes | 42 | 3291 | 78.6 | 80.3 | 97.4 | 95.4 | 97.4 | 10.7 | 92.2 |
| deployed | no | 5 | 671 | 72.7 | 69.7 | 98.1 | 96.7 | 98.1 | 100.0 | 91.8 |
| deployed | yes | 56 | 8136 | 71.7 | 68.2 | 96.7 | 91.7 | 96.7 | 23.2 | 89.1 |

