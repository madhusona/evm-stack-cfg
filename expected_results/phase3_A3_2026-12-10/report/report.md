# Phase 3 results (RQ2, RQ3)

Descriptive; see PROTOCOL.md, Amendment 2. Sections marked A3 are the post hoc sensitivity analyses of Amendment 3. The common subset is defined by the tools of Amendment 2 only.

## Hand-built programs (30)

| Tool | Programs analysed | Exact on static sites | Static precision % | Static recall % | Edges from invalid-target sites | Edges from unreachable sites | Failed |
|---|---|---|---|---|---|---|---|
| backward | 30 | 13 | 100.0 | 52.1 | 0 | 2 | — |
| stack | 30 | 26 | 100.0 | 57.4 | 0 | 0 | — |
| stackset | 30 | 29 | 100.0 | 98.9 | 0 | 0 | — |
| stackset_k4 | 30 | 29 | 100.0 | 73.4 | 0 | 0 | — |
| stackset_k64 | 30 | 30 | 100.0 | 100.0 | 0 | 0 | — |
| ethersolve | 28 | 26 | 100.0 | 97.8 | 1 | 0 | p01:crash, p19:crash |
| evmlisa | 30 | 27 | 100.0 | 80.9 | 1 | 1 | — |
| evmlisa_l16 | 30 | 27 | 100.0 | 80.9 | 1 | 1 | — |
| evmlisa_l64 | 30 | 27 | 100.0 | 80.9 | 1 | 1 | — |
| evmlisa_h64_l20 | 30 | 27 | 100.0 | 80.9 | 1 | 1 | — |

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
| evmlisa_l16 | {'ok': 100} | 92.6 / 92.6 | 86.0 / 86.0 | 33 | 89.4 / 89.4 | — | 1.308 / 5.749 | 283.6 / 435.9 |
| evmlisa_l64 | {'ok': 100} | 86.0 / 86.0 | 89.9 / 89.9 | 28 | 93.4 / 93.4 | — | 3.223 / 21.657 | 698.0 / 1014.6 |
| evmlisa_h64_l20 | {'ok': 100} | 91.7 / 91.7 | 86.9 / 86.9 | 30 | 90.0 / 90.0 | — | 1.611 / 7.004 | 353.8 / 700.0 |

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
| evmlisa_l16 | {'ok': 100} | 93.8 / 93.8 | 93.7 / 93.7 | 28 | 94.3 / 94.3 | — | 1.19 / 3.321 | 263.0 / 344.6 |
| evmlisa_l64 | {'ok': 100} | 92.2 / 92.2 | 97.1 / 97.1 | 18 | 97.2 / 97.2 | — | 1.813 / 8.692 | 365.7 / 818.1 |
| evmlisa_h64_l20 | {'ok': 100} | 93.5 / 93.5 | 94.2 / 94.2 | 27 | 94.9 / 94.9 | — | 1.309 / 3.143 | 284.3 / 501.9 |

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
| evmlisa_l16 | {'ok': 100} | 99.2 / 98.1 | 97.8 / 95.7 | 4 | 96.4 / 94.8 | — | 1.147 / 3.302 | 259.4 / 353.0 |
| evmlisa_l64 | {'ok': 100} | 98.4 / 96.0 | 98.9 / 97.4 | 3 | 97.5 / 96.7 | — | 2.135 / 9.378 | 521.5 / 872.2 |
| evmlisa_h64_l20 | {'ok': 100} | 99.1 / 97.7 | 98.2 / 96.1 | 4 | 96.7 / 95.4 | — | 1.147 / 4.008 | 273.1 / 604.4 |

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
| evmlisa_l16 | {'ok': 100} | 93.8 / 93.1 | 79.1 / 77.7 | 20 | 93.4 / 92.1 | — | 1.772 / 10.305 | 290.0 / 445.8 |
| evmlisa_l64 | {'ok': 100} | 87.6 / 86.4 | 82.0 / 80.8 | 17 | 96.2 / 95.5 | — | 4.631 / 21.162 | 760.4 / 919.1 |
| evmlisa_h64_l20 | {'ok': 100} | 92.7 / 92.0 | 80.0 / 78.7 | 20 | 94.0 / 93.0 | — | 2.094 / 11.942 | 371.8 / 660.9 |

## paris_off: 97 contracts; reference usable for 40 (excluded: {'cap': 57}); common subset 40

| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|
| backward | {'ok': 97} | 99.5 / 99.5 | 63.8 / 63.8 | 40 | 62.9 / 62.9 | {'resolved': 14767, 'unresolved': 5180} | 0.061 / 0.121 | 25.4 / 32.5 |
| stack | {'ok': 97} | 100.0 / 100.0 | 63.0 / 63.0 | 26 | 63.5 / 63.5 | {'resolved': 10943, 'not_reached': 8706, 'partially_resolved': 269, 'unresolved': 29} | 0.061 / 0.122 | 27.4 / 32.4 |
| stackset | {'ok': 97} | 95.1 / 95.1 | 97.3 / 97.3 | 7 | 97.1 / 97.1 | {'resolved': 18156, 'not_reached': 1374, 'unresolved': 48, 'partially_resolved': 369} | 0.081 / 0.161 | 29.5 / 33.1 |
| stackset_k4 | {'ok': 97} | 95.0 / 95.0 | 96.9 / 96.9 | 7 | 93.4 / 93.4 | {'resolved': 17690, 'not_reached': 1818, 'unresolved': 67, 'partially_resolved': 372} | 0.081 / 0.142 | 25.7 / 33.4 |
| stackset_k64 | {'ok': 97} | 95.1 / 95.1 | 97.3 / 97.3 | 7 | 97.1 / 97.1 | {'resolved': 18158, 'not_reached': 1374, 'unresolved': 48, 'partially_resolved': 367} | 0.081 / 0.202 | 25.1 / 34.0 |
| ethersolve | {'ok': 97} | 99.8 / 99.8 | 100.0 / 100.0 | 0 | 99.9 / 99.9 | — | 0.283 / 0.766 | 93.8 / 338.8 |
| evmlisa | {'ok': 97} | 95.2 / 95.2 | 88.2 / 88.2 | 17 | 86.2 / 86.2 | — | 1.127 / 3.985 | 278.9 / 335.6 |
| evmlisa_l16 | {'ok': 97} | 92.1 / 92.1 | 91.1 / 91.1 | 13 | 89.7 / 89.7 | — | 1.35 / 5.711 | 280.6 / 440.2 |
| evmlisa_l64 | {'ok': 97} | 85.2 / 85.2 | 93.6 / 93.6 | 10 | 93.5 / 93.5 | — | 3.223 / 17.661 | 701.8 / 1064.0 |
| evmlisa_h64_l20 | {'ok': 97} | 91.2 / 91.2 | 91.8 / 91.8 | 13 | 90.3 / 90.3 | — | 1.772 / 8.058 | 353.6 / 684.7 |

## paris_opt: 97 contracts; reference usable for 40 (excluded: {'cap': 57}); common subset 40

| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|
| backward | {'ok': 97} | 99.8 / 99.8 | 73.1 / 73.1 | 40 | 73.5 / 73.5 | {'resolved': 8535, 'unresolved': 1712} | 0.061 / 0.109 | 21.6 / 26.2 |
| stack | {'ok': 97} | 100.0 / 100.0 | 65.4 / 65.4 | 20 | 67.5 / 67.5 | {'resolved': 6103, 'not_reached': 3995, 'partially_resolved': 131, 'unresolved': 18} | 0.061 / 0.102 | 22.9 / 26.1 |
| stackset | {'ok': 97} | 95.5 / 95.5 | 98.3 / 98.3 | 3 | 99.2 / 99.2 | {'resolved': 9943, 'not_reached': 139, 'unresolved': 11, 'partially_resolved': 154} | 0.062 / 0.141 | 23.7 / 26.4 |
| stackset_k4 | {'ok': 97} | 96.5 / 96.5 | 96.4 / 96.4 | 3 | 94.7 / 94.7 | {'resolved': 9521, 'not_reached': 546, 'unresolved': 24, 'partially_resolved': 156} | 0.061 / 0.121 | 21.6 / 26.7 |
| stackset_k64 | {'ok': 97} | 95.5 / 95.5 | 98.3 / 98.3 | 3 | 99.2 / 99.2 | {'resolved': 9943, 'not_reached': 139, 'unresolved': 11, 'partially_resolved': 154} | 0.081 / 0.182 | 21.6 / 26.4 |
| ethersolve | {'ok': 97} | 100.0 / 100.0 | 100.0 / 100.0 | 0 | 99.9 / 99.9 | — | 0.283 / 0.403 | 84.4 / 167.9 |
| evmlisa | {'ok': 97} | 97.4 / 97.4 | 91.4 / 91.4 | 14 | 91.2 / 91.2 | — | 1.047 / 2.276 | 219.5 / 303.6 |
| evmlisa_l16 | {'ok': 97} | 94.9 / 94.9 | 94.4 / 94.4 | 13 | 94.3 / 94.3 | — | 1.149 / 3.042 | 270.5 / 353.5 |
| evmlisa_l64 | {'ok': 97} | 93.2 / 93.2 | 97.2 / 97.2 | 10 | 97.2 / 97.2 | — | 1.993 / 8.037 | 416.7 / 869.7 |
| evmlisa_h64_l20 | {'ok': 97} | 94.8 / 94.8 | 94.5 / 94.5 | 13 | 94.9 / 94.9 | — | 1.43 / 3.343 | 282.3 / 501.9 |

## paris_ir: 97 contracts; reference usable for 43 (excluded: {'cap': 54}); common subset 12

| Tool | Status | Precision % (all / common) | Recall % (all / common) | Missed-edge contracts (common) | Observed-edge coverage % (all / common) | Jump-site states | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|
| backward | {'ok': 97} | 99.9 / 100.0 | 85.3 / 84.3 | 7 | 81.2 / 78.5 | {'resolved': 8259, 'unresolved': 898} | 0.061 / 0.101 | 20.2 / 24.8 |
| stack | {'ok': 97} | 100.0 / 100.0 | 89.6 / 90.3 | 4 | 83.1 / 81.5 | {'resolved': 6934, 'not_reached': 2066, 'partially_resolved': 156, 'unresolved': 1} | 0.061 / 0.101 | 21.1 / 25.5 |
| stackset | {'ok': 97} | 100.0 / 100.0 | 99.5 / 99.0 | 2 | 98.9 / 98.2 | {'resolved': 8678, 'not_reached': 310, 'partially_resolved': 141, 'unresolved': 28} | 0.061 / 0.122 | 22.2 / 25.5 |
| stackset_k4 | {'ok': 97} | 100.0 / 100.0 | 99.5 / 99.0 | 2 | 97.1 / 95.8 | {'resolved': 8430, 'not_reached': 564, 'partially_resolved': 136, 'unresolved': 27} | 0.061 / 0.121 | 20.5 / 25.6 |
| stackset_k64 | {'ok': 97} | 100.0 / 100.0 | 99.5 / 99.0 | 2 | 98.9 / 98.2 | {'resolved': 8678, 'not_reached': 310, 'partially_resolved': 141, 'unresolved': 28} | 0.081 / 0.142 | 20.4 / 25.9 |
| ethersolve | {'rejected': 57, 'ok': 40} | 100.0 / 100.0 | 97.8 / 97.8 | 1 | 99.4 / 99.4 | — | 0.262 / 0.646 | 82.8 / 437.7 |
| evmlisa | {'ok': 97} | 99.5 / 98.2 | 97.3 / 96.0 | 2 | 94.6 / 92.4 | — | 0.967 / 2.232 | 191.9 / 289.1 |
| evmlisa_l16 | {'ok': 97} | 99.2 / 97.3 | 98.7 / 97.3 | 2 | 96.7 / 95.3 | — | 1.068 / 2.654 | 253.8 / 349.5 |
| evmlisa_l64 | {'ok': 97} | 98.4 / 94.8 | 99.5 / 99.3 | 1 | 97.8 / 97.2 | — | 2.275 / 8.575 | 491.1 / 881.1 |
| evmlisa_h64_l20 | {'ok': 97} | 99.2 / 97.3 | 98.9 / 98.0 | 2 | 97.2 / 96.1 | — | 1.188 / 4.01 | 276.6 / 561.2 |

## A3.A EVM-LiSA configurations (post hoc)

Same rows as the corpus tables, with EVM-LiSA's own jump counts summed over contracts it analysed. Common: the common subset of Amendment 2, less contracts where this configuration failed.

| Corpus | Configuration | Status | Precision % (all / common) | Recall % (all / common) | Common n | Coverage % (all / common) | Jumps: total / resolved / unsound / maybe unsound / definitely unreachable / maybe unreachable | Time s (median / p95) | Max RSS MB (median / p95) |
|---|---|---|---|---|---|---|---|---|---|
| modern_off | evmlisa ({stack_set_size: 8, stack_size: 32}) | {'ok': 100} | 95.4 / 95.4 | 83.8 / 83.8 | 62 | 85.8 / 85.8 | 21800 / 19417 / 94 / 0 / 1287 / 1002 | 1.373 / 4.798 | 269.7 / 333.1 |
| modern_off | evmlisa_l16 ({stack_set_size: 16, stack_size: 32}) | {'ok': 100} | 92.6 / 92.6 | 86.0 / 86.0 | 62 | 89.4 / 89.4 | 21800 / 19699 / 195 / 0 / 432 / 1474 | 1.308 / 5.749 | 283.6 / 435.9 |
| modern_off | evmlisa_l64 ({stack_set_size: 64, stack_size: 32}) | {'ok': 100} | 86.0 / 86.0 | 89.9 / 89.9 | 62 | 93.4 / 93.4 | 21800 / 19832 / 465 / 0 / 106 / 1397 | 3.223 / 21.657 | 698.0 / 1014.6 |
| modern_off | evmlisa_h64_l20 ({stack_set_size: 20, stack_size: 64}) | {'ok': 100} | 91.7 / 91.7 | 86.9 / 86.9 | 62 | 90.0 / 90.0 | 21800 / 19751 / 201 / 0 / 462 / 1386 | 1.611 / 7.004 | 353.8 / 700.0 |
| modern_opt | evmlisa ({stack_set_size: 8, stack_size: 32}) | {'ok': 100} | 96.3 / 96.3 | 90.4 / 90.4 | 62 | 91.1 / 91.1 | 11112 / 10437 / 25 / 0 / 482 / 168 | 0.968 / 2.259 | 210.0 / 281.8 |
| modern_opt | evmlisa_l16 ({stack_set_size: 16, stack_size: 32}) | {'ok': 100} | 93.8 / 93.8 | 93.7 / 93.7 | 62 | 94.3 / 94.3 | 11112 / 10557 / 63 / 0 / 183 / 309 | 1.19 / 3.321 | 263.0 / 344.6 |
| modern_opt | evmlisa_l64 ({stack_set_size: 64, stack_size: 32}) | {'ok': 100} | 92.2 / 92.2 | 97.1 / 97.1 | 62 | 97.2 / 97.2 | 11112 / 10627 / 145 / 0 / 47 / 293 | 1.813 / 8.692 | 365.7 / 818.1 |
| modern_opt | evmlisa_h64_l20 ({stack_set_size: 20, stack_size: 64}) | {'ok': 100} | 93.5 / 93.5 | 94.2 / 94.2 | 62 | 94.9 / 94.9 | 11112 / 10565 / 69 / 0 / 102 / 376 | 1.309 / 3.143 | 284.3 / 501.9 |
| modern_ir | evmlisa ({stack_set_size: 8, stack_size: 32}) | {'ok': 100} | 99.5 / 98.7 | 96.5 / 94.4 | 17 | 94.4 / 92.2 | 10055 / 9654 / 17 / 0 / 191 / 193 | 0.905 / 2.32 | 191.4 / 286.7 |
| modern_ir | evmlisa_l16 ({stack_set_size: 16, stack_size: 32}) | {'ok': 100} | 99.2 / 98.1 | 97.8 / 95.7 | 17 | 96.4 / 94.8 | 10055 / 9682 / 41 / 0 / 51 / 281 | 1.147 / 3.302 | 259.4 / 353.0 |
| modern_ir | evmlisa_l64 ({stack_set_size: 64, stack_size: 32}) | {'ok': 100} | 98.4 / 96.0 | 98.9 / 97.4 | 17 | 97.5 / 96.7 | 10055 / 9726 / 95 / 0 / 20 / 214 | 2.135 / 9.378 | 521.5 / 872.2 |
| modern_ir | evmlisa_h64_l20 ({stack_set_size: 20, stack_size: 64}) | {'ok': 100} | 99.1 / 97.7 | 98.2 / 96.1 | 17 | 96.7 / 95.4 | 10055 / 9721 / 41 / 0 / 66 / 227 | 1.147 / 4.008 | 273.1 / 604.4 |
| deployed | evmlisa ({stack_set_size: 8, stack_size: 32}) | {'ok': 100} | 96.6 / 96.2 | 77.5 / 76.1 | 28 | 91.2 / 89.3 | 31043 / 29117 / 29 / 0 / 1376 / 521 | 1.329 / 8.166 | 271.2 / 340.5 |
| deployed | evmlisa_l16 ({stack_set_size: 16, stack_size: 32}) | {'ok': 100} | 93.8 / 93.1 | 79.1 / 77.7 | 28 | 93.4 / 92.1 | 31043 / 29297 / 64 / 0 / 967 / 715 | 1.772 / 10.305 | 290.0 / 445.8 |
| deployed | evmlisa_l64 ({stack_set_size: 64, stack_size: 32}) | {'ok': 100} | 87.6 / 86.4 | 82.0 / 80.8 | 28 | 96.2 / 95.5 | 31043 / 29489 / 221 / 0 / 389 / 944 | 4.631 / 21.162 | 760.4 / 919.1 |
| deployed | evmlisa_h64_l20 ({stack_set_size: 20, stack_size: 64}) | {'ok': 100} | 92.7 / 92.0 | 80.0 / 78.7 | 28 | 94.0 / 93.0 | 31043 / 29382 / 71 / 0 / 928 / 662 | 2.094 / 11.942 | 371.8 / 660.9 |
| paris_off | evmlisa ({stack_set_size: 8, stack_size: 32}) | {'ok': 97} | 95.2 / 95.2 | 88.2 / 88.2 | 40 | 86.2 / 86.2 | 19947 / 17827 / 82 / 0 / 1308 / 730 | 1.127 / 3.985 | 278.9 / 335.6 |
| paris_off | evmlisa_l16 ({stack_set_size: 16, stack_size: 32}) | {'ok': 97} | 92.1 / 92.1 | 91.1 / 91.1 | 40 | 89.7 / 89.7 | 19947 / 18083 / 166 / 0 / 543 / 1155 | 1.35 / 5.711 | 280.6 / 440.2 |
| paris_off | evmlisa_l64 ({stack_set_size: 64, stack_size: 32}) | {'ok': 97} | 85.2 / 85.2 | 93.6 / 93.6 | 40 | 93.5 / 93.5 | 19947 / 18195 / 419 / 0 / 111 / 1222 | 3.223 / 17.661 | 701.8 / 1064.0 |
| paris_off | evmlisa_h64_l20 ({stack_set_size: 20, stack_size: 64}) | {'ok': 97} | 91.2 / 91.2 | 91.8 / 91.8 | 40 | 90.3 / 90.3 | 19947 / 18129 / 183 / 0 / 457 / 1178 | 1.772 / 8.058 | 353.6 / 684.7 |
| paris_opt | evmlisa ({stack_set_size: 8, stack_size: 32}) | {'ok': 97} | 97.4 / 97.4 | 91.4 / 91.4 | 40 | 91.2 / 91.2 | 10247 / 9655 / 18 / 0 / 470 / 104 | 1.047 / 2.276 | 219.5 / 303.6 |
| paris_opt | evmlisa_l16 ({stack_set_size: 16, stack_size: 32}) | {'ok': 97} | 94.9 / 94.9 | 94.4 / 94.4 | 40 | 94.3 / 94.3 | 10247 / 9765 / 57 / 0 / 144 / 281 | 1.149 / 3.042 | 270.5 / 353.5 |
| paris_opt | evmlisa_l64 ({stack_set_size: 64, stack_size: 32}) | {'ok': 97} | 93.2 / 93.2 | 97.2 / 97.2 | 40 | 97.2 / 97.2 | 10247 / 9827 / 132 / 0 / 46 / 242 | 1.993 / 8.037 | 416.7 / 869.7 |
| paris_opt | evmlisa_h64_l20 ({stack_set_size: 20, stack_size: 64}) | {'ok': 97} | 94.8 / 94.8 | 94.5 / 94.5 | 40 | 94.9 / 94.9 | 10247 / 9772 / 56 / 0 / 107 / 312 | 1.43 / 3.343 | 282.3 / 501.9 |
| paris_ir | evmlisa ({stack_set_size: 8, stack_size: 32}) | {'ok': 97} | 99.5 / 98.2 | 97.3 / 96.0 | 12 | 94.6 / 92.4 | 9157 / 8857 / 16 / 0 / 149 / 135 | 0.967 / 2.232 | 191.9 / 289.1 |
| paris_ir | evmlisa_l16 ({stack_set_size: 16, stack_size: 32}) | {'ok': 97} | 99.2 / 97.3 | 98.7 / 97.3 | 12 | 96.7 / 95.3 | 9157 / 8891 / 39 / 0 / 53 / 174 | 1.068 / 2.654 | 253.8 / 349.5 |
| paris_ir | evmlisa_l64 ({stack_set_size: 64, stack_size: 32}) | {'ok': 97} | 98.4 / 94.8 | 99.5 / 99.3 | 12 | 97.8 / 97.2 | 9157 / 8949 / 64 / 0 / 16 / 128 | 2.275 / 8.575 | 491.1 / 881.1 |
| paris_ir | evmlisa_h64_l20 ({stack_set_size: 20, stack_size: 64}) | {'ok': 97} | 99.2 / 97.3 | 98.9 / 98.0 | 12 | 97.2 / 96.1 | 9157 / 8932 / 47 / 0 / 28 / 150 | 1.188 / 4.01 | 276.6 / 561.2 |

## A3.B Cancun versus Paris, same contracts (post hoc; EVM-target compatibility sensitivity)

Recall: contracts whose reference is usable under both targets and whose tool returned a CFG under both. Coverage: contracts traced and analysed under both.

| Mode | Tool | Status Cancun | Status Paris | Recall n | Recall % Cancun / Paris | Coverage n | Coverage % Cancun / Paris |
|---|---|---|---|---|---|---|---|
| off | backward | {'ok': 100} | {'ok': 97} | 40 | 63.8 / 63.8 | 97 | 62.7 / 62.9 |
| off | stack | {'ok': 100} | {'ok': 97} | 40 | 63.0 / 63.0 | 97 | 63.4 / 63.5 |
| off | stackset | {'ok': 100} | {'ok': 97} | 40 | 97.3 / 97.3 | 97 | 97.1 / 97.1 |
| off | stackset_k4 | {'ok': 100} | {'ok': 97} | 40 | 96.9 / 96.9 | 97 | 93.3 / 93.4 |
| off | stackset_k64 | {'ok': 100} | {'ok': 97} | 40 | 97.3 / 97.3 | 97 | 97.1 / 97.1 |
| off | ethersolve | {'ok': 100} | {'ok': 97} | 40 | 7.6 / 100.0 | 97 | 8.5 / 99.9 |
| off | evmlisa | {'ok': 100} | {'ok': 97} | 40 | 88.2 / 88.2 | 97 | 86.2 / 86.2 |
| off | evmlisa_l16 | {'ok': 100} | {'ok': 97} | 40 | 91.1 / 91.1 | 97 | 89.7 / 89.7 |
| off | evmlisa_l64 | {'ok': 100} | {'ok': 97} | 40 | 93.6 / 93.6 | 97 | 93.5 / 93.5 |
| off | evmlisa_h64_l20 | {'ok': 100} | {'ok': 97} | 40 | 91.9 / 91.8 | 97 | 90.4 / 90.3 |
| opt | backward | {'ok': 100} | {'ok': 97} | 40 | 73.1 / 73.1 | 97 | 73.4 / 73.5 |
| opt | stack | {'ok': 100} | {'ok': 97} | 40 | 65.4 / 65.4 | 97 | 67.2 / 67.5 |
| opt | stackset | {'ok': 100} | {'ok': 97} | 40 | 98.3 / 98.3 | 97 | 99.2 / 99.2 |
| opt | stackset_k4 | {'ok': 100} | {'ok': 97} | 40 | 96.4 / 96.4 | 97 | 94.6 / 94.7 |
| opt | stackset_k64 | {'ok': 100} | {'ok': 97} | 40 | 98.3 / 98.3 | 97 | 99.2 / 99.2 |
| opt | ethersolve | {'ok': 100} | {'ok': 97} | 40 | 15.0 / 100.0 | 97 | 16.2 / 99.9 |
| opt | evmlisa | {'ok': 100} | {'ok': 97} | 40 | 91.2 / 91.4 | 97 | 91.1 / 91.2 |
| opt | evmlisa_l16 | {'ok': 100} | {'ok': 97} | 40 | 94.4 / 94.4 | 97 | 94.4 / 94.3 |
| opt | evmlisa_l64 | {'ok': 100} | {'ok': 97} | 40 | 97.3 / 97.2 | 97 | 97.3 / 97.2 |
| opt | evmlisa_h64_l20 | {'ok': 100} | {'ok': 97} | 40 | 94.5 / 94.5 | 97 | 94.9 / 94.9 |
| ir | backward | {'ok': 100} | {'ok': 97} | 43 | 85.3 / 85.3 | 97 | 81.2 / 81.2 |
| ir | stack | {'ok': 100} | {'ok': 97} | 43 | 90.5 / 89.6 | 97 | 83.2 / 83.1 |
| ir | stackset | {'ok': 100} | {'ok': 97} | 43 | 99.6 / 99.5 | 97 | 98.9 / 98.9 |
| ir | stackset_k4 | {'ok': 100} | {'ok': 97} | 43 | 99.6 / 99.5 | 97 | 97.3 / 97.1 |
| ir | stackset_k64 | {'ok': 100} | {'ok': 97} | 43 | 99.6 / 99.5 | 97 | 98.9 / 98.9 |
| ir | ethersolve | {'ok': 42, 'rejected': 58} | {'ok': 40, 'rejected': 57} | 12 | 3.7 / 97.8 | 40 | 3.5 / 99.4 |
| ir | evmlisa | {'ok': 100} | {'ok': 97} | 43 | 97.3 / 97.3 | 97 | 94.8 / 94.6 |
| ir | evmlisa_l16 | {'ok': 100} | {'ok': 97} | 43 | 98.6 / 98.7 | 97 | 96.8 / 96.7 |
| ir | evmlisa_l64 | {'ok': 100} | {'ok': 97} | 43 | 99.5 / 99.5 | 97 | 97.8 / 97.8 |
| ir | evmlisa_h64_l20 | {'ok': 100} | {'ok': 97} | 43 | 98.9 / 98.9 | 97 | 97.1 / 97.2 |

## Hand-built programs: stricter scoring (clarification C1)

Edges from invalid-target and unreachable sites count as wrong in precision and exactness; data-dependent sites stay out. The static-site columns above are the protocol's primary metric.

| Tool | Precision %, static sites | Precision %, strict | Exact, static sites | Exact, strict | Not exact, strict |
|---|---|---|---|---|---|
| backward | 100.0 | 96.1 | 13/30 | 11/30 | p03, p04, p05, p06, p07, p08, p09, p10, p11, p12, p14, p15, p16, p17, p18, p19, p25, p29, p30 |
| stack | 100.0 | 100.0 | 26/30 | 26/30 | p07, p08, p09, p12 |
| stackset | 100.0 | 100.0 | 29/30 | 29/30 | p12 |
| stackset_k4 | 100.0 | 100.0 | 29/30 | 29/30 | p12 |
| stackset_k64 | 100.0 | 100.0 | 30/30 | 30/30 | — |
| ethersolve | 100.0 | 98.9 | 26/28 | 25/28 | p18, p23, p29 |
| evmlisa | 100.0 | 97.4 | 27/30 | 25/30 | p08, p09, p12, p23, p30 |
| evmlisa_l16 | 100.0 | 97.4 | 27/30 | 25/30 | p08, p09, p12, p23, p30 |
| evmlisa_l64 | 100.0 | 97.4 | 27/30 | 25/30 | p08, p09, p12, p23, p30 |
| evmlisa_h64_l20 | 100.0 | 97.4 | 27/30 | 25/30 | p08, p09, p12, p23, p30 |

## A3.D Hand-built programs: programs whose static-site edges are not exact, per configuration (post hoc)

| Tool | Programs analysed | Exact | Not exact |
|---|---|---|---|
| backward | 30 | 13 | p03, p04, p05, p06, p07, p08, p09, p10, p11, p12, p14, p15, p16, p17, p18, p19, p29 |
| stack | 30 | 26 | p07, p08, p09, p12 |
| stackset | 30 | 29 | p12 |
| stackset_k4 | 30 | 29 | p12 |
| stackset_k64 | 30 | 30 | — |
| ethersolve | 28 | 26 | p18, p29 |
| evmlisa | 30 | 27 | p08, p09, p12 |
| evmlisa_l16 | 30 | 27 | p08, p09, p12 |
| evmlisa_l64 | 30 | 27 | p08, p09, p12 |
| evmlisa_h64_l20 | 30 | 27 | p08, p09, p12 |

## A3.C Recall: pooled (primary), macro-averaged, and pooled without the largest contract (post hoc)

The largest contract has the most reference edges (chosen from the reference alone). Each cell: all / common.

| Corpus | Largest contract (reference edges of all usable) | Tool | Pooled % | Pooled 95% bootstrap interval (A3.D) | Macro % | Pooled without largest % |
|---|---|---|---|---|---|---|
| legacy | 39777 (28 of 2179) | backward | 81.6 / 81.6 | [81.2, 82.1] / [81.2, 82.1] | 81.9 / 81.9 | 81.7 / 81.7 |
| legacy | 39777 (28 of 2179) | stack | 100.0 / 100.0 | [100.0, 100.0] / [100.0, 100.0] | 100.0 / 100.0 | 100.0 / 100.0 |
| legacy | 39777 (28 of 2179) | stackset | 100.0 / 100.0 | [100.0, 100.0] / [100.0, 100.0] | 100.0 / 100.0 | 100.0 / 100.0 |
| legacy | 39777 (28 of 2179) | ethersolve | 100.0 / 100.0 | [100.0, 100.0] / [100.0, 100.0] | 100.0 / 100.0 | 100.0 / 100.0 |
| legacy | 39777 (28 of 2179) | evmlisa | 100.0 / 100.0 | [100.0, 100.0] / [100.0, 100.0] | 100.0 / 100.0 | 100.0 / 100.0 |
| modern_off | m089 (591 of 8496) | backward | 62.4 / 62.4 | [61.8, 63.2] / [61.8, 63.2] | 63.8 / 63.8 | 62.5 / 62.5 |
| modern_off | m089 (591 of 8496) | stack | 55.1 / 55.1 | [49.3, 62.0] / [49.4, 61.9] | 69.7 / 69.7 | 57.0 / 57.0 |
| modern_off | m089 (591 of 8496) | stackset | 94.7 / 94.7 | [91.6, 97.5] / [91.6, 97.5] | 96.9 / 96.9 | 95.9 / 95.9 |
| modern_off | m089 (591 of 8496) | stackset_k4 | 92.6 / 92.6 | [89.3, 95.8] / [89.4, 95.9] | 95.9 / 95.9 | 93.8 / 93.8 |
| modern_off | m089 (591 of 8496) | stackset_k64 | 94.7 / 94.7 | [91.5, 97.6] / [91.6, 97.5] | 96.9 / 96.9 | 95.9 / 95.9 |
| modern_off | m089 (591 of 8496) | ethersolve | 6.6 / 6.6 | [6.1, 7.2] / [6.1, 7.2] | 8.3 / 8.3 | 6.6 / 6.6 |
| modern_off | m089 (591 of 8496) | evmlisa | 83.8 / 83.8 | [81.2, 86.9] / [81.2, 86.9] | 90.9 / 90.9 | 84.9 / 84.9 |
| modern_off | m089 (591 of 8496) | evmlisa_l16 | 86.0 / 86.0 | [83.3, 89.1] / [83.3, 89.0] | 92.4 / 92.4 | 87.0 / 87.0 |
| modern_off | m089 (591 of 8496) | evmlisa_l64 | 89.9 / 89.9 | [87.5, 92.6] / [87.5, 92.6] | 94.8 / 94.8 | 90.8 / 90.8 |
| modern_off | m089 (591 of 8496) | evmlisa_h64_l20 | 86.9 / 86.9 | [84.2, 89.9] / [84.2, 90.0] | 93.1 / 93.1 | 88.0 / 88.0 |
| modern_opt | m089 (318 of 4023) | backward | 72.2 / 72.2 | [71.0, 73.5] / [71.1, 73.5] | 75.2 / 75.2 | 72.2 / 72.2 |
| modern_opt | m089 (318 of 4023) | stack | 59.8 / 59.8 | [55.0, 65.7] / [55.1, 65.8] | 74.5 / 74.5 | 60.6 / 60.6 |
| modern_opt | m089 (318 of 4023) | stackset | 98.5 / 98.5 | [96.8, 99.9] / [96.8, 99.9] | 99.5 / 99.5 | 99.0 / 99.0 |
| modern_opt | m089 (318 of 4023) | stackset_k4 | 94.4 / 94.4 | [90.6, 98.3] / [90.6, 98.2] | 98.1 / 98.1 | 95.4 / 95.4 |
| modern_opt | m089 (318 of 4023) | stackset_k64 | 98.5 / 98.5 | [96.8, 99.9] / [96.8, 99.9] | 99.5 / 99.5 | 99.0 / 99.0 |
| modern_opt | m089 (318 of 4023) | ethersolve | 13.1 / 13.1 | [12.2, 14.4] / [12.2, 14.4] | 18.0 / 18.0 | 13.3 / 13.3 |
| modern_opt | m089 (318 of 4023) | evmlisa | 90.4 / 90.4 | [88.2, 93.0] / [88.1, 92.9] | 95.2 / 95.2 | 91.2 / 91.2 |
| modern_opt | m089 (318 of 4023) | evmlisa_l16 | 93.7 / 93.7 | [91.9, 95.6] / [91.8, 95.7] | 96.8 / 96.8 | 94.4 / 94.4 |
| modern_opt | m089 (318 of 4023) | evmlisa_l64 | 97.1 / 97.1 | [95.6, 98.6] / [95.6, 98.6] | 98.5 / 98.5 | 97.8 / 97.8 |
| modern_opt | m089 (318 of 4023) | evmlisa_h64_l20 | 94.2 / 94.2 | [92.4, 96.0] / [92.4, 96.0] | 97.1 / 97.1 | 94.8 / 94.8 |
| modern_ir | m061 (155 of 2135) | backward | 84.8 / 83.0 | [82.3, 87.8] / [79.4, 88.5] | 89.8 / 87.5 | 85.6 / 83.0 |
| modern_ir | m061 (155 of 2135) | stack | 88.4 / 84.3 | [84.1, 93.0] / [74.4, 95.7] | 94.3 / 91.5 | 88.7 / 84.3 |
| modern_ir | m061 (155 of 2135) | stackset | 99.1 / 97.8 | [97.9, 99.8] / [95.0, 100.0] | 99.6 / 99.0 | 99.0 / 97.8 |
| modern_ir | m061 (155 of 2135) | stackset_k4 | 99.1 / 97.8 | [97.8, 99.8] / [95.1, 100.0] | 99.6 / 99.0 | 99.0 / 97.8 |
| modern_ir | m061 (155 of 2135) | stackset_k64 | 99.1 / 97.8 | [97.9, 99.8] / [95.1, 100.0] | 99.6 / 99.0 | 99.0 / 97.8 |
| modern_ir | m061 (155 of 2135) | ethersolve | 2.8 / 2.8 | [2.1, 4.2] / [2.1, 4.2] | 4.7 / 4.7 | 2.8 / 2.8 |
| modern_ir | m061 (155 of 2135) | evmlisa | 96.5 / 94.4 | [95.1, 98.1] / [91.8, 98.4] | 98.4 / 97.3 | 96.7 / 94.4 |
| modern_ir | m061 (155 of 2135) | evmlisa_l16 | 97.8 / 95.7 | [96.5, 99.2] / [93.1, 99.7] | 99.1 / 98.1 | 97.9 / 95.7 |
| modern_ir | m061 (155 of 2135) | evmlisa_l64 | 98.9 / 97.4 | [97.8, 99.8] / [94.9, 100.0] | 99.5 / 98.8 | 98.9 / 97.4 |
| modern_ir | m061 (155 of 2135) | evmlisa_h64_l20 | 98.2 / 96.1 | [96.9, 99.5] / [93.4, 99.6] | 99.3 / 98.2 | 98.3 / 96.1 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | backward | 66.0 / 64.2 | [61.5, 73.3] / [60.4, 70.8] | 71.6 / 69.4 | 70.5 / 68.3 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | stack | 41.7 / 39.3 | [27.2, 62.1] / [25.4, 61.3] | 65.5 / 63.9 | 57.2 / 55.9 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | stackset | 66.9 / 65.3 | [44.1, 95.2] / [41.6, 96.5] | 92.6 / 93.0 | 92.0 / 93.3 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | stackset_k4 | 64.8 / 63.0 | [42.5, 93.2] / [40.3, 94.4] | 91.5 / 91.6 | 89.5 / 90.4 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | stackset_k64 | 66.9 / 65.3 | [44.0, 95.3] / [41.7, 96.5] | 92.6 / 93.0 | 92.0 / 93.3 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | ethersolve | 9.6 / 9.6 | [6.3, 11.5] / [6.3, 11.5] | 10.8 / 10.8 | 7.9 / 7.9 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | evmlisa | 77.5 / 76.1 | [69.0, 88.7] / [68.0, 88.1] | 89.5 / 88.7 | 86.7 / 86.0 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | evmlisa_l16 | 79.1 / 77.7 | [70.3, 90.4] / [69.3, 89.7] | 91.0 / 90.3 | 88.6 / 87.9 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | evmlisa_l64 | 82.0 / 80.8 | [72.5, 93.9] / [71.4, 93.8] | 93.9 / 93.5 | 92.4 / 92.1 |
| deployed | 0xc9bc04e93d5c50ab7bccddf8e7a23792f167507c (2623 of 7580) | evmlisa_h64_l20 | 80.0 / 78.7 | [71.3, 91.3] / [70.1, 90.8] | 91.9 / 91.3 | 89.7 / 89.1 |
| paris_off | m066 (293 of 3692) | backward | 63.8 / 63.8 | [62.7, 65.1] / [62.7, 65.1] | 64.9 / 64.9 | 63.9 / 63.9 |
| paris_off | m066 (293 of 3692) | stack | 63.0 / 63.0 | [54.3, 73.4] / [54.5, 73.7] | 77.4 / 77.4 | 64.3 / 64.3 |
| paris_off | m066 (293 of 3692) | stackset | 97.3 / 97.3 | [95.0, 99.6] / [95.0, 99.6] | 99.0 / 99.0 | 98.0 / 98.0 |
| paris_off | m066 (293 of 3692) | stackset_k4 | 96.9 / 96.9 | [94.6, 99.4] / [94.6, 99.4] | 98.9 / 98.9 | 97.9 / 97.9 |
| paris_off | m066 (293 of 3692) | stackset_k64 | 97.3 / 97.3 | [95.0, 99.6] / [95.0, 99.6] | 99.0 / 99.0 | 98.0 / 98.0 |
| paris_off | m066 (293 of 3692) | ethersolve | 100.0 / 100.0 | [100.0, 100.0] / [100.0, 100.0] | 100.0 / 100.0 | 100.0 / 100.0 |
| paris_off | m066 (293 of 3692) | evmlisa | 88.2 / 88.2 | [84.6, 93.1] / [84.7, 93.1] | 94.7 / 94.7 | 89.2 / 89.2 |
| paris_off | m066 (293 of 3692) | evmlisa_l16 | 91.1 / 91.1 | [87.7, 95.3] / [87.6, 95.2] | 96.1 / 96.1 | 92.2 / 92.2 |
| paris_off | m066 (293 of 3692) | evmlisa_l64 | 93.6 / 93.6 | [90.6, 97.0] / [90.6, 97.1] | 97.4 / 97.4 | 94.7 / 94.7 |
| paris_off | m066 (293 of 3692) | evmlisa_h64_l20 | 91.8 / 91.8 | [88.6, 95.7] / [88.6, 95.9] | 96.5 / 96.5 | 92.9 / 92.9 |
| paris_opt | m061 (166 of 1742) | backward | 73.1 / 73.1 | [70.8, 76.0] / [70.8, 76.0] | 76.7 / 76.7 | 73.8 / 73.8 |
| paris_opt | m061 (166 of 1742) | stack | 65.4 / 65.4 | [55.9, 78.3] / [56.1, 78.0] | 82.2 / 82.2 | 68.3 / 68.3 |
| paris_opt | m061 (166 of 1742) | stackset | 98.3 / 98.3 | [95.2, 100.0] / [95.1, 100.0] | 99.5 / 99.5 | 98.2 / 98.2 |
| paris_opt | m061 (166 of 1742) | stackset_k4 | 96.4 / 96.4 | [92.3, 100.0] / [92.2, 100.0] | 99.0 / 99.0 | 97.3 / 97.3 |
| paris_opt | m061 (166 of 1742) | stackset_k64 | 98.3 / 98.3 | [95.2, 100.0] / [95.1, 100.0] | 99.5 / 99.5 | 98.2 / 98.2 |
| paris_opt | m061 (166 of 1742) | ethersolve | 100.0 / 100.0 | [100.0, 100.0] / [100.0, 100.0] | 100.0 / 100.0 | 100.0 / 100.0 |
| paris_opt | m061 (166 of 1742) | evmlisa | 91.4 / 91.4 | [88.3, 95.6] / [88.3, 95.6] | 96.7 / 96.7 | 92.6 / 92.6 |
| paris_opt | m061 (166 of 1742) | evmlisa_l16 | 94.4 / 94.4 | [92.1, 97.2] / [92.1, 97.2] | 97.7 / 97.7 | 94.8 / 94.8 |
| paris_opt | m061 (166 of 1742) | evmlisa_l64 | 97.2 / 97.2 | [95.3, 99.1] / [95.3, 99.1] | 98.7 / 98.7 | 97.1 / 97.1 |
| paris_opt | m061 (166 of 1742) | evmlisa_h64_l20 | 94.5 / 94.5 | [92.2, 97.3] / [92.2, 97.3] | 97.7 / 97.7 | 94.9 / 94.9 |
| paris_ir | m061 (155 of 1615) | backward | 85.3 / 84.3 | [82.2, 89.3] / [78.8, 94.1] | 90.9 / 90.2 | 86.4 / 84.3 |
| paris_ir | m061 (155 of 1615) | stack | 89.6 / 90.3 | [86.6, 93.2] / [84.8, 98.9] | 94.7 / 94.7 | 90.1 / 90.3 |
| paris_ir | m061 (155 of 1615) | stackset | 99.5 / 99.0 | [99.1, 99.9] / [98.1, 100.0] | 99.8 / 99.5 | 99.5 / 99.0 |
| paris_ir | m061 (155 of 1615) | stackset_k4 | 99.5 / 99.0 | [99.1, 99.9] / [98.1, 100.0] | 99.8 / 99.5 | 99.5 / 99.0 |
| paris_ir | m061 (155 of 1615) | stackset_k64 | 99.5 / 99.0 | [99.1, 99.9] / [98.1, 100.0] | 99.8 / 99.5 | 99.5 / 99.0 |
| paris_ir | m061 (155 of 1615) | ethersolve | 97.8 / 97.8 | [92.1, 100.0] / [92.1, 100.0] | 98.3 / 98.3 | 97.8 / 97.8 |
| paris_ir | m061 (155 of 1615) | evmlisa | 97.3 / 96.0 | [96.0, 98.7] / [93.3, 100.0] | 98.8 / 98.5 | 97.5 / 96.0 |
| paris_ir | m061 (155 of 1615) | evmlisa_l16 | 98.7 / 97.3 | [97.6, 99.7] / [94.8, 100.0] | 99.5 / 99.2 | 98.8 / 97.3 |
| paris_ir | m061 (155 of 1615) | evmlisa_l64 | 99.5 / 99.3 | [99.1, 99.9] / [98.5, 100.0] | 99.8 / 99.8 | 99.6 / 99.3 |
| paris_ir | m061 (155 of 1615) | evmlisa_h64_l20 | 98.9 / 98.0 | [98.2, 99.7] / [96.3, 100.0] | 99.6 / 99.4 | 99.1 / 98.0 |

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
| paris_off | no | 95 | 13082 | 62.8 | 63.9 | 97.1 | 93.3 | 97.1 | 99.9 | 86.3 |
| paris_off | yes | 2 | 333 | 64.9 | 48.6 | 97.9 | 97.9 | 97.9 | 100.0 | 83.2 |
| paris_opt | no | 95 | 6696 | 73.4 | 68.0 | 99.2 | 94.5 | 99.2 | 99.9 | 91.2 |
| paris_opt | yes | 2 | 187 | 74.9 | 48.7 | 100.0 | 100.0 | 100.0 | 100.0 | 88.8 |
| paris_ir | no | 40 | 2931 | 78.5 | 81.5 | 98.2 | 95.8 | 98.2 | 99.4 | 92.4 |

