# Example build findings (Phase 1, update 1)

Plugin defects and friction reported by the agents that built the five examples in `examples/`. Each example was built blind to its quality bar, by an agent that did not write the bar. Severity: high, med, low.

**Fix round (14 December 2026):** 60 of 62 rows are fixed, 1 is partly fixed (E6) and 1 is open (N11). `docs/dev/phase1-update-1.md` §9 maps each finding to its change. After the fix round, 2,674 tests pass with 100 % line and branch coverage, and all five examples and all eight eval runs pass `npu-gate ci`. The frozen examples were not edited: they show the new checks as advisory, and ADAS shows one `dangling-reference` warning.

## adas-vision-soc

Built on gf180mcu, TTGF27a, tile estimate, automotive on, EDA vendor Siemens. G0 3/3, G1 12/12, G2 11/11; `npu-gate ci` passes. Tags `npu/adas-vision-soc/G0`–`G2`. About 55 web pages read, about 47 cited.

| # | Severity | Area | Finding | Suggested fix | Status |
| --- | --- | --- | --- | --- | --- |
| A1 | med | `npu-state init --tile`, skills/init, pdk-anchors | Tile shapes are Sky130 only: GF180 offers 1x1, 1x2, 2x2, 3x2, 4x2, 3x4, 4x4, but the CLI rejects 3x4 and 4x4 and accepts 6x2 and 8x2. The init skill gives the Sky130 tile size (about 167 × 108 µm) for every PDK; GF180 is about 340 × 160 µm | Validate tile shapes per PDK or shuttle; add GF180 and IHP tile data | fixed: per-PDK shapes and boxes in `npu_harness.tiles` from the Tiny Tapeout tool files; IHP offers 12 shapes up to 8x4 |
| A2 | med | `npu-trace validate` vs benchmark-normalization | The validator rejects `WL-01, [A5]` in the Source column of an OURS benchmark row, while the skill and `normalize.py lint` allow WL-, MR- and ADR- IDs there | Align the validator with the skill | fixed |
| A3 | med | skills/gate | The gate skill commits before `npu-gate record` and never commits `.npu/state.json` or the new gate record afterwards, so a pushed repo carries stale state | Add a post-record commit step | fixed |
| A4 | med | skills/gate step 4 | Approving documents (next major version, Approved, revision row) is manual; a naive script breaks on the risk register, whose Revision history is not the last section | Add an `npu-gate approve-docs` helper | fixed |
| A5 | low | versioning scope | The risk register is versioned but no gate approves it; the G0 record stores `doc_versions: {}` although the register exists at G0 | Approve and record the risk register at G0 (and re-record at G1/G2) | fixed |
| A6 | low | check `business_case_refreshed` | Passes on the "## S2 refresh" heading alone over a placeholder line | Require the brief link and the weighted totals | fixed |
| A7 | low | nre-cost-model template | `nre-inputs.toml` header omits the "Qualification" category that the script accepts and the automotive note asks for | Update the header comment | fixed |
| A8 | low | `competitors.py lint` | Expects the ID to match the Product cell exactly, forcing renames; undated vendor pages always warn | Normalise IDs against product names; allow an "undated" marker | fixed |
| A9 | low | workload-catalogue skill | NLP-centric columns (sequence lengths, TTFT); vision accelerators need reinterpretation | Add vision workload guidance and columns | fixed |
| A10 | low | gate auto mode | Auto mode requires the user's explicit yes at G1 and G2; unattended runs have no reviewer convention | Document an unattended reviewer convention | fixed |
| A11 | low | evidence | No lint enforces evidence tags on numbers; only spot checks | Add an untagged-number lint to `npu-trace validate` (warning) | fixed |
| A12 | low | citations | Cross-document citations such as "srs.md version 0.2" go stale after approval | Cite document IDs without versions, or refresh at approval | fixed |

Could not source: GF180 Tiny Tapeout tile and pricing; power figures for EyeQ6 Lite, TDA4VM/VL, CV2FS/CV22FS and R-Car V3M; TOPS for CV2FS/CV22FS, V3M and CV3-AD685; audited front-camera benchmarks; front-camera SoC ASP and attach rate; 16 nm density, IP, EDA and qualification costs; item-level FTTI and mission profile.

## edge-llm-m2

Built on sky130, TTSKY27a, tile estimate (ADR-0004 chose 8x2), EDA vendor Synopsys. G0 3/3, G1 12/12, G2 11/11; `npu-gate ci` passes. Tags `npu/edge-llm-m2/G0`–`G2`. About 44 web sources cited.

Blind-rule note: `docs/dev/phase1-update-1.md` §8 named each example's bar reference products (not the parameters or ranges). The names were removed from the spec on 2026-12-14; the three examples still building could have read them earlier.

| # | Severity | Area | Finding | Suggested fix | Status |
| --- | --- | --- | --- | --- | --- |
| E1 | high | skills/gate step 4.4, `gitinfo.py` | The skill says to skip the commit when the git top level is not the project root, but `npu-gate record` still stores HEAD and tags the parent repo, so a project nested in another repo gets a tag on an unrelated commit. The suggested message `docs(product-research): approve for G<n>` is ambiguous when several projects share a repo | Commit with `-- <project path>` in nested repos; make `record` warn when the project is nested; put the project name in the message | fixed |
| E2 | med | `validators._source_check` vs benchmark-normalization | Same as A2: OURS rows citing WL-, MR- or ADR- IDs fail `npu-trace validate` | Allow those IDs for OURS rows | fixed |
| E3 | med | `validators._EXAMPLE` | `\(\s*example\b` failed G1 on a revision-history author cell "product owner (example)" | Match the upper-case EXAMPLE token only, in machine-table cells | fixed |
| E4 | med | shuttle-selection `open-shuttles.md` §8 | No time-to-silicon criterion, so "Deadline fit" ranks a later shuttle above the earlier one | Add a time-to-silicon criterion | fixed |
| E5 | med | competitor-scorecard `scoring-method.md` | No criteria set for an edge LLM plus vision module | Add an "edge LLM + vision module" set | fixed |
| E6 | med | ppa-budget `pdk-anchors.md` | No commercial-node (16/12 nm) logic, SRAM or PHY density anchors | Ship vetted public anchors or a documented Low-confidence default | partly: N7/N5/N4 anchors and a 16 nm bitcell added, Low confidence; no absolute 16/12 nm logic density could be verified |
| E7 | low | check `business_case_refreshed` | Same as A6 | — | fixed |
| E8 | low | `competitors.py lint`, `normalize.py lint` | Same as A8: undated vendor pages always warn | Accept an explicit `undated` marker | fixed |
| E9 | low | evidence | Same as A11 | — | fixed |
| E10 | low | harness-setup CI template | A workflow under `examples/<name>/.github/workflows/` never runs on GitHub; only the plugin's `ci.yaml` covers examples | Say so in the template comment | fixed |
| E11 | low | benchmark-normalization | No helper for model-size normalisation (3B-equivalent tokens/s, YOLO-equivalent frames/s) | Add a scaling subcommand to `normalize.py` | fixed |

Could not source: global industrial-PC units; competitor volume prices; Hailo-10H node and bus width; Ara240 precision; MLPerf results for any competitor; Sky130 tile price; 16/12 nm densities and IP/EDA fees; M.2 connector current rating.

## secure-iot-mcu

Built on sky130, TTSKY27a, tile fixed at 2x2, EDA vendor Cadence. G0 3/3, G1 12/12, G2 11/11; `npu-gate ci` passes. Tags `npu/secure-iot-mcu/G0`–`G2`. 36 web sources cited, about 45 read. Fixed-tile fit: the full pilot wish (about 27.8 kGE, 0.104 mm², a 6x2) was cut to a 4-lane NPU slice, 32-byte buffer and host-driven sequencer (0.0346 mm²) in the owner's 2x2; six options ranked, choice in ADR-0001.

| # | Severity | Area | Finding | Suggested fix | Status |
| --- | --- | --- | --- | --- | --- |
| I1 | med | skills/gate step 4.4 | Same as E1: the skill commits only when the git top level is the project root, while `record` tags in any work tree | See E1 | fixed |
| I2 | med | `npu-trace validate PATH --project-dir DIR` | PATH is resolved under DIR, so a repo-relative path is doubled and reported unreadable | Try the current directory first, or document it | fixed |
| I3 | med | validator vs benchmark-normalization | Same as A2 | — | fixed |
| I4 | med | competitor-scorecard `scoring-method.md` | No wireless-MCU criteria set (radio current, sensitivity, TX power) | Add a wireless-MCU set | fixed |
| I5 | med | shuttle-selection fixed mode, `tile_fit.py` | Fixed mode needs a second run to confirm the chosen fit, but the skill defines one `tile-fit.toml`; "Selected: options 1 to N" follows savings rank while the skill says choose by impact | Let options carry `selected = true` and recompute the fit in one file | fixed |
| I6 | med | skills/gate auto mode | Same as A10: no documented approver for unattended runs | — | fixed |
| I7 | low | datasheet-mining `seed-landscape.md` | No embedded or secure wireless MCU entries | Add them | fixed |
| I8 | low | checks `business_case_refreshed`, `mrd_differentiators` | Same as A6; `mrd_differentiators` counts bullets but not the product manager's dated agreement line (G1-H8) | Check the agreement line | fixed |
| I9 | low | `npu-gate record` G2 | `doc_versions` omits concept documents re-approved at G2 (workload catalogue 2.0) | Record every versioned document changed since the last gate | fixed |
| I10 | low | versioning scope | Same as A5: the risk register is never approved | — | fixed |
| I11 | low | tile area | ppa-budget template uses 334 × 225 µm for a Sky130 2x2; init and shuttle-selection use 4 × 167 × 108 µm | Use one source per PDK in `pdk-anchors.md` | fixed: one geometry source (`pdk-anchors.md` §5 = `npu_harness.tiles`); a Sky130 2x2 is 334.88 × 225.76 µm |
| I12 | low | lints | Same as A8 | — | fixed |
| I13 | low | contract §4 evidence rule | Unclear whether a row's tag covers numbers repeated in other cells; about 150 tags were copied | State that one tag per row covers the row | fixed |
| I14 | low | harness-setup CLAUDE.md template | No row for the document prefix or for preset and owner-fixed settings | Add them | fixed |
| I15 | low | `nre_model.py` | Warns "unused tag" for sources cited only in prose | Count prose citations | fixed |

Could not source: Sky130 tile and dev-kit prices; chip prices for the EFR32MG24, nRF54LM20B, Balletto B1, STM32WBA55 and ESP32-H2; MLPerf Tiny results for wireless MCUs; PSA levels for several competitors; Bluetooth LE unit shipments; 40 nm NVM, SRAM and radio areas and costs.

## smart-camera-soc

Built on ihp-sg13g2, TTIHP27a, tile estimate (pilot: a 16-MAC NPU slice on a 4x4-tile project), EDA vendor Synopsys. G0 3/3, G1 12/12, G2 11/11; `npu-gate ci` passes. Tags `npu/smart-camera-soc/G0`–`G2`. 34 web sources cited, 38 read.

| # | Severity | Area | Finding | Suggested fix | Status |
| --- | --- | --- | --- | --- | --- |
| C1 | med | validator vs benchmark-normalization | Same as A2 | — | fixed |
| C2 | med | competitor-scorecard | The vision/CNN criteria set has no ISP or encoder criterion; `scorecard.py gaps` names a tied neutral (unpublished) score as the best competitor; `quadrant` labels a lower-is-better axis "High Whole-SoC power" | Add a camera SoC set; break ties toward published values; invert labels for lower-is-better criteria | fixed |
| C3 | med | evidence | Same as A11; the agent imported `untagged_numbers` from `evals/score_phase1.py` | Add `npu-trace evidence` | fixed |
| C4 | med | versioning scope | Same as A5 | — | fixed |
| C5 | med | gate auto mode | Same as A10 | — | fixed |
| C6 | low | skills/gate step 4 | Same as E1, for every project under `examples/` | — | fixed |
| C7 | low | datasheet-mining `seed-landscape.md` | No camera SoCs; the skill points to `open-ip-landscape.md`, which blind runs skip | Add camera SoCs to the seed landscape | fixed |
| C8 | low | check `no_placeholders` | Flags "TBD" quoted from a vendor datasheet in a Gaps paragraph | Ignore quoted text, or limit to machine-table cells | fixed |
| C9 | low | `npu-trace validate` path | Same as I2 | — | fixed |
| C10 | low | `market_model.py` tags | Warns "unused tag" when a tag appears only inside another tag's text; generated blocks force TOML tag numbers to match the host document | Count nested citations; document the numbering rule | fixed |
| C11 | low | units | `normalize.py` and the workload skill have no MPixel/s or encoder-throughput units | Add them | fixed |
| C12 | low | CI template | Same as E10 | — | fixed |

Could not source: professional IP-camera unit count (60 M assumed); doorbell shipments; camera SoC volume prices; power for RV1106, RV1126B, V861 and CV25S; Ambarella TOPS; Ingenic, SigmaStar and Amlogic datasheets; 22 nm mask cost and densities; TTIHP27a price; several standards pages (permission prompts timed out).

## client-npu-ip

Built on sky130, TTSKY27a, tile fixed at 4x2, EDA vendor Cadence. G0 3/3, G1 12/12, G2 11/11; `npu-gate ci` passes. Tags `npu/client-npu-ip/G0`–`G2`. About 60 web sources. Fixed-tile fit: a replica of the MVP slice needs 0.308 mm² against 0.0866 mm² usable in 4x2; ADR-0001 chose a 4x4 INT8 array with an INT4 mode, a time-shared requantiser, streamed operands and a reduced softmax/RMSNorm unit (80,344 µm², 92.7 % of usable).

| # | Severity | Area | Finding | Suggested fix | Status |
| --- | --- | --- | --- | --- | --- |
| N1 | med | validator vs benchmark-normalization | Same as A2 | — | fixed |
| N2 | med | skills/gate step 4.4 vs `npu-gate record` | Same as E1; on a shared branch the tag can land on another agent's commit | Check that HEAD touches the project path, or take `--commit` | fixed |
| N3 | med | `tile_fit.py` | No mutually exclusive option groups; all savings are summed | Add an `exclusive_group` key | fixed |
| N4 | low | skills/gate | Same as A3: gate record and state are not committed after recording | — | fixed |
| N5 | low | checks `business_case_refreshed`, `mrd_differentiators` | Same as A6; `mrd_differentiators` counts a "Dropped from S1" bullet | Count only differentiator bullets | fixed |
| N6 | low | `npu-trace validate` path | Same as I2 | — | fixed |
| N7 | low | versioning scope | Same as A5 | — | fixed |
| N8 | low | `market_model.py` | JSON totals add unit counts across segments whose units differ | Total only segments with the same unit | fixed |
| N9 | low | business model | No "IP licensing" value; neither model script handles licence fees or royalties | Add `ip-licensing` and a royalty model | fixed |
| N10 | low | contract | Unclear how concept documents edited after G1 and before G2 are handled | Say so in the contract and the gate skill | fixed |
| N11 | low | owner defaults | SRS SW rows default to product-manager, awkward for an IP block | Let the segment set owner defaults | open (next round) |

Could not source: NPU-only power, area and TOPS/W for any shipping client NPU; Intel NPU 4 scratchpad size; licensable-IP benchmark results; royalty rates and licence fees; the licensable share of the PC market; the Sky130 4x2 tile price; production MAC energy and SRAM density.

## Found by the reviewers

| # | Severity | Area | Finding | Suggested fix | Status |
| --- | --- | --- | --- | --- | --- |
| R1 | med | `npu-trace` | A spec sheet cited SPEC-517, which does not exist, and every gate passed: the trace check reads table cells only, not IDs cited in prose | Report dangling IDs cited anywhere in a document | fixed: `npu-trace validate` warns `dangling-reference` (finds ADAS SPEC-517) |
