# G3 and G4 hardening in 0.7.0: migration report

This report belongs to the [Phase 2 interface contract](phase2-contract.md), which holds the binding text of every rule named here (each marked "added in 0.7.0"). It says why the rules exist, what an existing project must add or change for each, which of the five example projects fail which checks today, and which review findings no check can see.

## 1. Why

Five example projects (`adas-vision-soc`, `client-npu-ip`, `edge-llm-m2`, `secure-iot-mcu`, `smart-camera-soc`) passed all 19 automated checks of G3 and all 14 of G4. Five independent reviewers then failed both gates in all five, on human-judgement items. The same eight gaps came back:

1. Quantised accuracy was asserted, not shown.
2. Datapath semantics (bias, zero point, clamp) were missing from the golden model, the Numerics table and the ISA together.
3. Commands had no path to their block or their data.
4. Registers were incomplete outside the core engine, or too narrow for the golden operands.
5. Resets, crossings and power sequences were missing against the documents' own rules.
6. The verification plan could not verify the pilot.
7. The pilot was under-specified or could not be built on its tile.
8. Process: S5 written while G3 was open, decisions left `Proposed`, undated sources, gaps reported as "not read", budget changes recorded in a risk.

The harness failed twice: the authoring skills let the gaps be written, and the checks could not see them. 0.7.0 changes both. A check was added only where data the project already writes can decide the question; a table was added only where no existing data could carry a rule that at least three of the five reviews needed.

## 2. What was automated and what stays with the reviewer

| Candidate | Outcome | What decides it, or why no data can |
| --- | --- | --- |
| Accuracy shown per workload | Automated: G3 `accuracy_evidenced`, new Accuracy table | Reads the Accuracy table and `## No accuracy target` of `numerics.md`, the `WL-` rows of the workload catalogue, the run store and `## Sources`. Five of five reviews. |
| The evidence used the scheme the design uses | Checklist: G3-H10 | The Scheme cell is prose; comparing it with the formats needs judgement (dynamic against static scales, for example). |
| Bias, zero point, clamp and rounding stated per op | Automated: G3 `numerics_valid`, new Datapath table | Reads the Datapath and Numerics tables and the signatures of the golden functions in `model/` (parsed, never run). Three of five reviews. |
| A `none:` in the Datapath table is true for the networks | Checklist: G3-H11 | Needs the networks' own layer definitions, which no project file holds. |
| ISA operands carry what the golden functions read | Automated: G3 `isa_operands_complete` | Reads the ISA table, `## Operands not carried`, the Numerics table and the golden function signatures. Four of five reviews. |
| Every op a command names has a Numerics row and a golden function | Already automated: `isa_numerics_mapped` | Unchanged. An operator named only in free text (a ReLU folded into a mode) is G3-H11 and G3-H12. |
| A command reaches its block | Automated: G4 `isa_delivered` | Reads the ISA table and the Port and Register tables: the mnemonic is named at a port or register of its block. Four of five reviews. |
| A command's operands and result can reach that block | Checklist: G4-H2 | Data reachability across ports is a graph question the Port table does not encode (address ports, request ports, widths against rates). |
| Register fields wide enough for the golden operands | Checklist: G4-H3 | No table says which field holds which golden parameter, and operand ranges live in the vectors, which the gate does not read. Two of five reviews. |
| Registers complete for every block that needs them | Checklist: G4-H3 | Whether a block needs registers is a design judgement. |
| A reset for every block on each of its clocks | Automated: G4 `clocks_valid` | Reads the Sub-block, Reset and Clock tables. |
| No reset shared by a switchable power domain and another | Automated: G4 `clocks_valid` | Reads the Reset table, the Sub-block table and the Power-domain tables. |
| A CDC row for every asynchronous input | Automated: G4 `clocks_valid` | Reads the Port table (Clock `async`, Protocol) and the CDC table. |
| No bus on a single-bit synchroniser | Automated: G4 `clocks_valid` | Reads the CDC Signal (bit range or a named port's Width) and connected ports across clocks. A signal described in prose ("status bits") stays G4-H4. |
| Return paths of buses across clocks | Automated: G4 `clocks_valid` | Reads the Port Protocol (AXI, AHB, APB, OBI, TL-UL, Wishbone) and the CDC table. Other read-back paths stay G4-H4. |
| Every S3 power state has a block budget | Automated: G4 `block_budget_valid` | Reads the S3 PPA budget, the S3 power-state table (shared `REQ-`), the Budget table and `## Roots not split`. Three of five reviews. |
| Every S3 power state has a sequence | Automated: G4 `power_intent_valid` | Reads the `Sequences` section of `power-intent.md` and the S3 state names. |
| A power sequence can run as written | Checklist: G4-H5 | Needs reasoning about order, isolation and what holds state. |
| The pilot blocks are verified in S6, bit-exactly | Automated: G4 `verification_planned` | Reads the VP table, the pilot blocks (the definition G5 uses) and the ISA table. Three of five reviews. |
| An S6 row states a property the pilot has and a test it can run | Checklist: G4-H7 | Needs the meaning of the Feature text. |
| Pilot area stands on counted cells | Automated: G4 `block_budget_valid`, new Pilot cell-count table | Reads the cell-count table, the `Area (pilot)` leaves and the PDK's cell areas (`npu_harness.edasynth.CELL_AREAS`). Three of five reviews, and the one tile built so far. |
| The counts are honest | Checklist: G4-H6 | The gate cannot count registers from prose. |
| Decisions are accepted | Automated: G3 and G4 `adrs_decided` | Reads every `ADR-` the stage's documents cite and the Status line of its record. Five of five reviews. |
| S5 not written while G3 is open | Automated: G4 `issued_after_architecture` | Reads the G3 record in the state and each S5 document's control-table Date. Five of five reviews. |
| Pilot pins of S5 agree with the frozen pin map | Checklist: G3-H20, G4-H2, G4-H8 (and G5-H15 for the tile itself) | The S3 pin map is not a machine table and differs per project; the Port table mixes pilot and production ports. One of five reviews, so no new table. |
| Pilot throughput against what its port can deliver | Checklist: G3-H20, G4-H1 | Needs the port's protocol overhead; one of five reviews. |
| Scan fits the pilot (area, flow, test-mode entry, pins) | Checklist: G4-H8; skill rule in `dft-architecture` | The DFT table has no area column; the cell-count floor now bounds the leaf the allowance sits in. |
| Sources dated | Checklist: G3-H2 | `npu-source check` already prints a note per undated source; a note is not a failure because a README on a branch has no date. |
| Survey gaps are "not disclosed", not "not read" | Checklist: G3-H1 | Free text. |
| A budget change is an ADR, not a risk | Checklist: G3-H7 | The gate cannot tell which number changed against which earlier one. |
| Safety mechanisms meet their time bound | Checklist: G3-H18 | One of five reviews (automotive only). |

## 3. What an existing project must add or change

The three new tables are validated wherever they appear and are never reported missing by `npu-trace validate`, so documents written before 0.7.0 still validate. The gate checks require them. A project whose G3 or G4 is already recorded keeps its record: `npu-gate ci` reports a new check on a decided gate as `new`, not as a failure. To bring such a project up to the new rules, open an ECO on the frozen documents; nothing forces it.

Work in this order. Each S4 step changes what the S5 steps read.

### S4, before G3

| Rule (check) | Add or change |
| --- | --- |
| Datapath table (`numerics_valid`) | In `numerics.md`, add `\| Op \| Bias \| Zero point \| Clamp \| Rounding \|` with one row per Numerics row whose Accumulator is not `—`. In each of Bias, Zero point and Clamp name the golden-function parameters that carry the term (`bias: INT32 per channel, added before the shift`), or `in <Op>: …` when another op applies it, or `none: <reason of three words or more>`. State the rounding. If the hardware applies a term the golden function lacks, change the golden model first, regenerate the vectors and rerun `npu-perf golden`. |
| Accuracy table (`accuracy_evidenced`) | In `numerics.md`, add `\| Workload \| Quality metric \| Reference \| Target \| Result \| Scheme \| Kind \| Evidence \| Fallback \| Req \|`. For each `WL-`: a `measured` row citing one fresh `import` or golden run, or a `cited` row whose sources are listed under `## Sources`, with a Result that meets the Target; or a line `- WL-NN: <reason>` under `## No accuracy target`. A `proxy` row is context only. Record an outside evaluation with `npu-perf import`. |
| Operands (`isa_operands_complete`) | In `isa.md`, name every parameter of each row's golden functions in the Operands cell (`src (x)`, `TAG_LEN[3:0]`), or list it under `## Operands not carried` as `- <MNEMONIC>: <parameter> <why>`. Do this after the Datapath table: a new bias or zero-point parameter becomes an operand here. |
| Decisions (`adrs_decided`) | Put every `Proposed` ADR that an S4 document cites to the user. On acceptance set `- Status: Accepted` with the user among the deciders. Re-point citations of a superseded ADR to its successor. An agent never accepts one. |
| Pilot defined (G3-H20, checklist) | In `architecture-spec.md`, say which blocks and commands the pilot carries, its throughput against its host port, and its pins from the frozen pin map. |

### S5, after G3 has passed

| Rule (check) | Add or change |
| --- | --- |
| Issued after G3 (`issued_after_architecture`) | Pass G3 first. Then re-issue every S5 document with the changes G3 caused: a new version, a revision row, a Date on or after the G3 decision. Changing only the date is a false record. |
| Command delivery (`isa_delivered`) | In `microarch-spec.md` or `register-map.md`, name each mnemonic (or its family, `DMA.*`) in the Description of the port, or in the Register, Fields or Description cell of the register, of its block that delivers it. Where no such port or register exists, the design has a hole: add the port or register. |
| Reset per block and clock (`clocks_valid`) | In `clock-reset.md`, give every Block and Clock pair of the Sub-block table a Reset row that is not `por`. |
| Own reset per switchable domain (`clocks_valid`) | Split a reset that serves a `Switchable Yes` domain and any other domain into one reset per domain, with the global reset as their Source. |
| Asynchronous inputs (`clocks_valid`) | For every `in` or `inout` port with Clock `async`: begin its Protocol with `clock`, `reset`, `analog`, `power` or `supply` when it is one of those, else add a CDC row with From clock `async` whose Signal names the port. |
| Buses (`clocks_valid`) | Move a CDC row whose Signal has a bit range above one bit, or names a port wider than one bit, off `2-flop` and `pulse` to `handshake`, `async-fifo`, `gray` or `other` with the reason. |
| Return paths (`clocks_valid`) | For each AXI, AHB, APB, OBI, TL-UL or Wishbone connection across clocks, add the CDC row of the response direction. |
| Sequences (`power_intent_valid`) | In `power-intent.md`, name every S3 power state in the `Sequences` section with how it is entered and left; the lowest states too. |
| Power-state roots (`block_budget_valid`) | In `block-budget.md`, give every S3 power, energy, current or time root that shares a `REQ-` with a power state a root row with child rows, or list its Metric under `## Roots not split` with the reason. |
| Pilot cell count (`block_budget_valid`) | Open-shuttle pilot only. Add `\| Block \| Flops \| Gates (NAND2) \| Macros (um2) \| Basis \|` with a row per pilot area leaf, counted from the registers, FIFOs and buffers the documents define. Raise any leaf below `Flops × area(dff) + Gates × area(nand2) + Macros`, then redo the PD fit. Delete zero-area `Area (pilot)` rows of blocks the pilot does not build: they make those blocks pilot blocks, here and at G5. |
| Pilot S6 rows (`verification_planned`) | Open-shuttle pilot only. Give every pilot block a VP row with Stage `S6`, and every pilot block that runs a Numerics op an `S6` simulation row whose goal says bit-exact against the golden model. Move production-only properties to a later stage. |
| Decisions (`adrs_decided`) | As at G3, for the ADRs the S5 documents cite. |

## 4. The five examples against the new checks

Run read-only on 2026-12-18 with this branch's `scripts/cli/npu-gate check G3|G4 --project-dir <example>` and `PYTHONDONTWRITEBYTECODE=1` against the examples as they stood when the reviews were written; nothing was written to them. Every example passes 18 of 22 checks at G3. At G4, `adas-vision-soc` and `edge-llm-m2` pass 10 of 17 and the other three 11 of 17. Every failure is on a rule added in 0.7.0: under the earlier rules all five still pass, and `npu-gate ci` still exits 0 on each (their G3 is open, so its checks are information only).

### G3

| Check | adas-vision-soc | client-npu-ip | edge-llm-m2 | secure-iot-mcu | smart-camera-soc |
| --- | --- | --- | --- | --- | --- |
| `numerics_valid` (Datapath rows missing) | fail, 6 ops | fail, 22 ops | fail, 15 ops | fail, 10 ops | fail, 12 ops |
| `accuracy_evidenced` (workloads unaccounted) | fail, 13 | fail, 14 | fail, 18 | fail, 16 | fail, 14 |
| `isa_operands_complete` (function and command pairs with a missing parameter) | fail, 14 | fail, 31 | fail, 30 | fail, 42 | fail, 28 |
| `adrs_decided` (ADRs not accepted) | fail, 3 | fail, 4 | fail, 2 | fail, 2 | fail, 4 |

### G4

| Check | adas-vision-soc | client-npu-ip | edge-llm-m2 | secure-iot-mcu | smart-camera-soc |
| --- | --- | --- | --- | --- | --- |
| `isa_delivered` (commands no port or register names) | fail, 10 | fail, 10 | fail, 18 | fail, 10 | fail, 5 |
| `clocks_valid`: reset per block and clock | fail, 9 | pass | fail, 4 | fail, 6 | fail, 1 |
| `clocks_valid`: reset shared with a switchable domain | fail, 2 | pass | pass | fail, 1 | fail, 2 |
| `clocks_valid`: asynchronous inputs without a row | fail, 3 | fail, 14 | fail, 7 | fail, 6 | fail, 60 |
| `clocks_valid`: bus on a single-bit synchroniser | pass | fail, 1 | pass | pass | pass |
| `clocks_valid`: return paths | fail, 10 | pass | pass | pass | pass |
| `power_intent_valid` (states without a sequence) | fail, 1 | pass | fail, 1 | pass | pass |
| `block_budget_valid`: power-state roots not split | fail, 10 | fail, 8 | fail, 9 | fail, 4 | fail, 10 |
| `block_budget_valid`: pilot leaves without a count | fail, 4 | fail, 3 | fail, 6 | fail, 3 | fail, 18 |
| `verification_planned`: pilot blocks without an S6 row | fail, 2 | fail, 3 | fail, 5 | fail, 3 | fail, 18 |
| `verification_planned`: datapath block without a bit-exact S6 row | fail, 1 | (its blocks have no S6 row) | fail, 1 | (its blocks have no S6 row) | (its blocks have no S6 row) |
| `adrs_decided` | fail, 2 | fail, 3 | fail, 2 | fail, 4 | fail, 3 |
| `issued_after_architecture` | fail, G3 open | fail, G3 open | fail, G3 open | fail, G3 open | fail, G3 open |

Notes on the counts:

- Many asynchronous-input findings are clock and reset input ports written with Protocol `wire` and Clock `async`: 50 of the 60 in `smart-camera-soc`, 6 of 7 in `edge-llm-m2`, 3 of 14 in `client-npu-ip`, 2 of 6 in `secure-iot-mcu`, 1 of 3 in `adas-vision-soc`. They need `clock` or `reset` as the first word of the Protocol, not a CDC row: a change of format, not a design fault. The rest are real: clock-gate enables said to be "synchronised inside the block" (`client-npu-ip`), wake and power-good pins, interrupt and error inputs, chip selects.
- `smart-camera-soc` shows 18 pilot blocks because `block-budget.md` gives every block an `Area (pilot)` row, 13 of them zero. Deleting the zero rows leaves the five blocks of the pilot die.
- A pilot leaf with a count row below its floor cannot appear until the count rows exist; the first rework round will show it.

### Do the failures match the reviews?

| Example | Reviewer failed | Check that now fails for the same cause | Match |
| --- | --- | --- | --- |
| adas-vision-soc | G3-H10: no INT8 result for its three networks | `accuracy_evidenced` | Yes |
| adas-vision-soc | G3-H18: fault-handling time against 10 ms | none | Checklist only |
| adas-vision-soc | G4-H2, G4-H3: pins and registers missing outside the engine | `isa_delivered` fails on other commands (DMA, vector unit) | Partly: the missing memory pins and pad registers are checklist only |
| adas-vision-soc | G4-H4: reset table and return-path crossings incomplete | `clocks_valid` (9 reset pairs, 10 return paths) | Yes |
| adas-vision-soc | G4-H7: S6 rows on pilot blocks test production properties | `verification_planned` (two pilot blocks without S6 rows, no bit-exact row on the array) | Partly: the production properties in S6 rows are checklist only |
| client-npu-ip | G3-H1: six competitors "not surveyed yet" | none | Checklist only |
| client-npu-ip | G3-H10: no accuracy for three Must workloads | `accuracy_evidenced` | Yes |
| client-npu-ip | G3-H11: ReLU clamp without a golden function | `numerics_valid` (no Datapath rows; the Clamp cell must then name a golden parameter) | Yes, once the rows are written |
| client-npu-ip | G3-H12: ELTWISE and REQUANT lack operands | `isa_operands_complete` | Yes |
| client-npu-ip | G4-H2: no address ports to the SRAM, doorbell tail lost | `isa_delivered` fails on other commands | Partly: address ports are checklist only |
| client-npu-ip | G4-H3: REQ_MULT 16 bits against 31-bit golden operands | none | Checklist only |
| client-npu-ip | G4-H5: Off state has no block budget | `block_budget_valid` (the Off root is not split) | Yes |
| client-npu-ip | G4-H7: no pre-silicon bit-exact row, no S6 row on the tile | `verification_planned` | Yes |
| edge-llm-m2 | G3-H10: the cited result used another scheme | `accuracy_evidenced` fails for the missing table | Partly: once the table exists, the Scheme mismatch makes the row a `proxy`, which the check rejects; telling `cited` from `proxy` is G3-H10 |
| edge-llm-m2 | G4-H2, G4-H3: TOKEN.OUT has no port or register at its block | `isa_delivered` | Yes |
| edge-llm-m2 | Advised: idle and standby roots have no block split | `block_budget_valid` | Yes |
| secure-iot-mcu | G3-H10, G3-H12: no input offset, zero point or clamp; operands missing | `numerics_valid`, `isa_operands_complete` (requantize `zero_point` and others) | Yes |
| secure-iot-mcu | G3-H12, G4-H2, G4-H3: the secure core cannot read the NVM image | `isa_delivered` fails on other commands | Partly: the read path is checklist only |
| secure-iot-mcu | G4-H4: `rst_sys_n` resets power-gated domains and the wake state | `clocks_valid` (reset shared with a switchable domain) | Yes |
| secure-iot-mcu | G4-H5: Off state, entry latency | `block_budget_valid` (Off and entry-latency roots) | Yes; the retention scope of the UPF is checklist only |
| secure-iot-mcu | G4-H7: rows that cannot show their requirement; no row for the pilot host interface | `verification_planned` (three pilot blocks without S6 rows) | Partly |
| secure-iot-mcu | Advised: pilot leaves, scan plan and area fit | `block_budget_valid` (no cell counts) | Yes for the leaves; scan is checklist only |
| smart-camera-soc | G3-H10: no accuracy evidence | `accuracy_evidenced` | Yes |
| smart-camera-soc | G3-H11, G3-H12: no bias anywhere | `numerics_valid` (Datapath rows), then `isa_operands_complete` | Yes |
| smart-camera-soc | G3-H12, G4-H3: no microcode format or load path; 16-bit count against 20-bit length | none | Checklist only |
| smart-camera-soc | G4-H1: pilot fed one MAC per cycle against a 16-MAC schedule | none | Checklist only (G3-H20, G4-H1) |
| smart-camera-soc | G4-H2: buffer has no address port, RMII pins missing | `isa_delivered` fails on other commands | Partly |
| smart-camera-soc | G4-H4: 2-bit state through 2-flop synchronisers; missing read-back crossings | `clocks_valid` fails on resets and inputs, not on this row | No: the Signal is prose ("status bits"). Name the signal with its bit range and the check sees it; until then G4-H4 |
| smart-camera-soc | G4-H5: the resume sequence cannot run | none | Checklist only |
| All five | ADRs still `Proposed` | `adrs_decided` | Yes |
| All five | S5 reviewed while G3 open | `issued_after_architecture` | Yes |

Every required item a reviewer failed on accuracy, datapath terms, operands, resets, power-state budgets or pilot verification now has a failing check in that example. Two kinds of failure are not design faults a reviewer reported but changes of format the new rules ask for: clock and reset ports that must say so in their Protocol, and the zero-area pilot rows of `smart-camera-soc`. The reviews did not examine every finding the checks print (each asynchronous input, each unsplit root), so those are for the rework to judge one by one.

## 5. Findings that stay with the reviewer

The checks read form. These remain human-judgement items, sharpened in the G3 and G4 checklists and stated in the authoring skills:

- Whether an accuracy row's evidence evaluated this workload with this scheme (G3-H10).
- Whether a `none:` in the Datapath table is true, and operators named only in free text (G3-H11).
- Whether the reasons under `## Operands not carried` hold (G3-H12).
- Whether a command's operands and result can reach its block, and whether every block that needs pins or registers has them (G4-H2, G4-H3).
- Register field widths against the golden operands (G4-H3).
- Crossings whose signal is described in prose, pulse spacing, and what a reset clears (G4-H4).
- Whether a power sequence can run (G4-H5).
- Whether the cell counts are honest (G4-H6).
- Whether an S6 row states a property the pilot has and a test it can run (G4-H7).
- The scan plan's area, flow, test-mode entry and pins (G4-H8).
- The pilot's pins against the frozen pin map and its throughput against its port (G3-H20, G4-H1, G4-H2).
- Survey coverage and source dates (G3-H1, G3-H2), budget changes outside an ADR (G3-H7), safety timing (G3-H18).

The reviewer's method for these is one trace: follow one command from the pilot's pins to its result through the pin map, a port, a register, the datapath, the counted area and the S6 test that runs it, and report the first step that cannot be built or tested.

## 6. Test fixtures

`tests/phase2kit.py` builds a project that passes all 22 G3 and 17 G4 checks, and `tests/phase3kit.py` still passes all 19 G5 checks on top of it. `tests/unit/test_checks_hardening.py` holds one failing case per rule. No repository test asserts that the example projects pass G3 or G4, and `npu-gate ci` still passes on them, so no assertion was marked as an expected failure.

## Revision history

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-12-18 | First issue, with 0.7.0. |
