# Phase 2 evaluation: architecture and plan (S4–S5, G3–G4)

16 December 2026 · plugin 0.5.0 · branch `feat/phase2-architecture`

## Summary

Main stage 2 is built, tested and health-checked. Five example projects were taken through S4 and S5, the harness was fixed and hardened from what they and two independent reviews found, and every automated check now passes.

The independent reviews are the main result. On both projects they sampled, they **failed G3 and G4 on required human-judgement items** while every automated check passed. They confirmed the references and numbers they spot-checked. So the evidence the harness forces is sound, but automated checks alone do not make a good architecture: the gate's human items are needed. For this reason the examples' G3 and G4 gates are **not recorded**: the projects need the rework the reviews list.

| Measure | Result |
| --- | --- |
| Test suite | 4,998 tests pass on Python 3.13 and 3.11; 100 % line and branch coverage of `lib/npu_harness`, `skills`, `evals` and `scripts` |
| Lint and health | `ruff check` and `ruff format --check` clean; `plugin_health.py` 0 errors, 0 warnings; `claude plugin validate --strict .` passes |
| Plugin inventory | 63 skills (17 command, 46 capability), 16 subagents, hooks on 6 events, 2 MCP servers (`sources`, `perfmodel`), 7 CLIs; about 9.8k always-on tokens |
| Example projects | All five pass G3 (17/17) and G4 (14/14) checks and `npu-gate ci`; automated scorer mean 99.8 / 100 ([summary.md](summary.md)) |
| Independent review | edge-llm-m2 and secure-iot-mcu: G3 fail, G4 fail on judgement items ([review-edge-llm-m2.md](review-edge-llm-m2.md), [review-secure-iot-mcu.md](review-secure-iot-mcu.md)) |
| Harness findings | 125 from the example runs and about 20 from the reviews; fixed in three rounds, the rest listed below |

## What was built

The binding interface is [docs/dev/phase2-contract.md](../../../docs/dev/phase2-contract.md). Six builders worked in parallel against it; then three fix rounds followed.

S4 is research-led:

1. **State-of-the-art survey** (`architecture-researcher`, `architecture-research`). A sourced Reference-architecture table and a Technique table, with every S2 competitor covered or named as a gap. There must be at least 6 references.
2. **Workload analysis** (`npu-perf workload`). Operations, bytes and arithmetic intensity per operator, for prefill and decode.
3. **Candidates and selection** (`architecture-selection`). At least 3 candidates are built from the survey and mapped to design points. They are modelled with `npu-perf sweep` and scored in a weighted matrix whose criteria cite `REQ-` IDs. The choice goes into an ADR.
4. **Proof.** KPIs must pass with the G3 margin, 10 % by default, at the selected point (and at an optional pilot point). The bit-exact golden model must pass its tests within its error bounds. The ISA, the architecture spec and the requirement allocation must be complete.

S5 covers the micro-architecture: ports, the register map with a SystemRDL writer, clocks, resets and CDC, power intent with a UPF draft writer, block budgets tied to the S3 budget, and the verification, DFT and physical-design plans.

Every number the documents take from the model cites a content-addressed run (`RUN-<10 hex>`) that records the hashes of its inputs. A run whose inputs changed is stale and fails G3.

## Example projects

Fresh agents with no knowledge of the build followed `/npu:arch` and `/npu:uarch` from the skill files alone. They played each subagent role in turn.

| Example | Survey (beyond template samples) | Candidates | Selected | KPIs (thinnest margin) | Golden tests |
| --- | --- | --- | --- | --- | --- |
| adas-vision-soc | 11 (6) | 4 | 2,560-MAC weight-stationary array + vector DSP, 1 GHz, 2 MB SRAM | 11 (11.8 %, power) | 74 |
| client-npu-ip | 10 (5) | 4 | 64×64 weight-stationary array of 4×4 tiles + fixed-function softmax/norm/activation, 1.4 GHz, 2 MB SRAM; pilot point for the 16-MAC tile | 11 + 3 pilot (12 %) | 79 |
| edge-llm-m2 | 8 (3) | 3 | 6,144-MAC hybrid array split into 8 clusters for decode, softmax/RMSNorm/RoPE/SiLU engines, 4 MB SRAM | 16 (20 %); decode 9.64 tokens/s vs ≥ 8 | 86 |
| secure-iot-mcu | 9 (8) | 4 | 16-MAC INT8 engine with its own flash port + OpenTitan-style secure subsystem | 9 (15.6 %, area) | 73 (FIPS 197, SP 800-38C) |
| smart-camera-soc | 8 (3) | 4 | 32×32 INT8 systolic array + vector unit, 600 MHz, 512 KB SRAM | all pass (13.9 %, concurrent pipeline) | 78 |

Every project has the required prefill and decode KPIs wherever a workload is a language model.

One agent hit a real design iteration. secure-iot-mcu's ECDH KPI failed by 7 %, and the agent moved the crypto engines to a faster clock rather than change the frozen target.

## Independent reviews

Each reviewer worked in a fresh context, as `gate-reviewer`, from the evidence only.

**What held up:**
- **References:** 9 of the 9 references checked match their sources. One table cell could not be verified.
- **KPIs:** four KPIs re-derived by hand reproduce the runs exactly.
- **Technology constants:** tagged and plausible for the stated nodes.
- **Selection matrices:** they recompute.
- **Golden-model crypto:** 448 of 448 vectors match OpenSSL.

**What failed (required items):**

| Item | edge-llm-m2 | secure-iot-mcu |
| --- | --- | --- |
| Survey depth | Ignores all seven S2 competitors | Ignores the S2 competitors' disclosed designs |
| Selection | A decode criterion rests on an inapplicable paper result (re-scoring keeps the choice) | Runner-up's loss partly rests on opinion scores |
| KPIs | One contrived KPI row | Energy at the 1.1 V core vs targets at 3.0 V; with a regulator the margin drops to about 7 % |
| Golden model | 8-bit softmax returns zeros on 4,096-long rows; no golden function for some operators | No golden function for CONV2D or the AES CBC/CTR/GCM modes |
| G4 | Ports, registers, power budget and test-mode entry incomplete; no firmware review | Timers, watchdog, NVM and key-load registers missing; power-state conflicts; 11 Must requirements without a verification row |

## Fixes made from the findings

**Round 1 (example runs):**
- Pilot design points (`Selected: Pilot`) and exact targets (`= X`).
- KPI margin tolerance that accepts `npu-perf`'s own rounding.
- KPI coverage through KPI, Numerics or ISA rows.
- Per-point model overrides: utilisation, area and energy constants, and fractional weight and KV bits.
- Block budgets in either scope; `Deferred` DFT rows.
- Retention `none`; an optional pilot UPF.
- Recursive `npu-trace evidence`; content-based linting of any `perf/*.toml`.
- The `.gitignore` template no longer hides `perf/runs/`.
- Migration notes for projects made before 0.5.0.
- Model-limitation guidance in the skills.

**Round 2 (independent reviews):**
- `sota_survey_valid` requires every S2 competitor to be covered.
- The golden template gains `softmax_i8_u16` (UINT16 output for rows up to 32,767). `softmax_i8` now refuses rows over 127. Long-row vectors and a row-sum check are enforced by `npu-perf golden` and G3.
- Guidance that every data-transforming operation needs a Numerics row, a golden function and production-size vectors.
- KPI rows only for Analysis- or Simulation-verified performance requirements; Inspection Musts need verification rows.
- `regulator_efficiency` for supply-referred power.
- `npu-gate check` warns when an earlier gate is open.
- `regmap.py --check` detects drift between the register table and the RDL.
- A warning for unpinned survey sources.
- New checklist items: partition against power states, and port and register sign-off.

**Round 3 (scoping):** `allocation_complete` judges only architecture allocation. Verification-plan coverage stays with `verification_planned` at G4, so drafting S5 early cannot fail G3. The examples gained the verification rows the stricter rule requires.

## Limits and open items

- **Gates not recorded.** The examples' automated checks pass, but the sampled reviews fail them on judgement items, and the other three examples were not reviewed. Recording G3 and G4 would also approve and commit the documents and tag the commits, which needs the user's approval.
- **Sources.** In this sandbox the network policy refused downloads from arXiv, Hot Chips, opentitan.org and some vendor sites. Those papers are cited by URL without being pinned, and G3 now warns about it.
- **Template anchoring.** The survey template's sample rows are real designs: TPU v1, Eyeriss, Gemmini, NVDLA, VTA and Coral NPU. Two surveys added only three references beyond them. The ground-truth comparison is therefore a transcription check, not proof of research.
- **Model fidelity.** The performance model is roofline-level:
  - one compute roof per design point, so non-NPU engines such as crypto are entered as operation counts;
  - SRAM capacity does not change traffic;
  - power is the average while busy.

  The skills document these limits and point to `npu-perf import` for Timeloop/Accelergy, ZigZag, SCALE-Sim, LLMCompass or ONNXim results.
- **Not built:**
  - a model with several engines per point;
  - a pilot die with its own supply in the UPF tooling;
  - a check of the partition against the S3 power states (now a checklist item);
  - new metrics such as µA and Mbit/s.
- **Agent eval suite.** The `claude plugin eval` suite was not run here, because Claude Code is not signed in inside this container.

## Architecture evaluation of all five examples

After the hardening rounds, every example was tested again and reviewed independently on one rubric (8 criteria, 40 points). The results are in [architecture-review/README.md](architecture-review/README.md).

**Tests:** every recorded run reproduces from its inputs, and every check and tool passes on all five projects. The one exception is a run that no document cites any more.

**Reviews (round 1):** all five projects fail G3 and G4 on judgement items, at a mean of 22.4 of 40.

**Round 2.** Plugin 0.6.0 fixed the round-1 harness defects, and every example was reworked. Five fresh reviewers then raised the mean to 26.8. smart-camera-soc passes G3 with conditions, and edge-llm-m2's G4 pre-review passes with conditions. The remaining common blocker is accuracy evidence for the chosen quantisation, which the harness does not yet ask for. Details are in [architecture-review/round2/README.md](architecture-review/round2/README.md). The weakest criteria are golden-model coverage and model fidelity. Every reference, KPI and selection matrix the reviewers re-checked was confirmed.

## Reproduce

```bash
python3 -m pytest -q --cov=lib/npu_harness --cov=skills --cov=evals --cov=scripts --cov-branch
ruff check . && ruff format --check .
python3 scripts/plugin_health.py && claude plugin validate --strict .
for d in examples/*/; do scripts/cli/npu-gate check G3 --project-dir "$d"; scripts/cli/npu-gate check G4 --project-dir "$d"; done
python3 evals/score_phase2.py examples/*/ --out evals/reports/phase2/summary.md
```
