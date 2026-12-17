# ADR-0010: Keyword listening without a core: hardware audio front end and an NPU listen sequencer

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect; to be accepted by the example's product owner at G3
- Stage: S4 (rework after the independent architecture review)
- Related: REQ-PWR-003, REQ-PWR-001, REQ-IF-006, REQ-NUM-002, REQ-PERF-001, BLK-afe, BLK-npu, BLK-aon, TECH-13, TECH-14, ADR-0007, RISK-021

## Context

The frozen S3 Listening state reads "Application core off; NPU running WL-01 10 times per second from the PDM front end; 16 KB retained; RTC on", with a 900 µW (300 µA) budget, a "keyword detected" exit and an NPU keyword interrupt among its wake sources [S1]. Version 0.2 of the architecture spec ran the MFCC front end, the pooling, the arg-max and the NPU driver on the application core, ten times a second, which the Listening state powers off: the partition contradicted the frozen power states (independent review, G3-H19). The S3 budget already gives the PDM front end and the features 150 µW of the listening budget [S2].

## Options

| Option | Summary | For | Against |
| --- | --- | --- | --- |
| A | Fixed-function audio front end (PDM decimation, MFCC with programmable coefficients) and a listen sequencer, average pool and keyword decision in the NPU; the core stays off | Meets the frozen state as written; no core in the loop; 17.6 µW for the front end, 122.8 µA in total (`performance-model.md`) | About 0.06 mm² of front end and 0.004 mm² of NPU logic; features fixed to the MFCC family the coefficient memory can express |
| B | A small always-on microcontroller core beside the NPU runs MFCC and the decision in firmware | Any feature in software | A third RISC-V core, its memory and its software in an always-on domain; more power than fixed logic for an FFT every 20 ms |
| C | ECO on `power-states.md`: wake the application core for each inference | No new hardware | Changes a frozen state the product owner approved; the core's 1.8 mW Run power for every MFCC and decision |
| D | Keep version 0.2 | — | Contradicts the frozen state; fails G3-H19 |

## Decision

We choose A. BLK-afe takes the PDM microphone at 800 kHz (the microphones' low-power range), decimates it to 16 kHz and computes the MLPerf Tiny MFCC features (30 ms Hann frames every 20 ms, 512-point FFT, 40 mel bands, 10 DCT coefficients) in integer hardware, bit-exact with `npu_golden.afe`, within 0.02 of TensorFlow's floating-point features; the coefficients sit in a memory the SDK fills, so other mel or DCT settings need no silicon change. Every fifth frame it writes the 49 × 10 INT8 window to SRAM and pulses `feat_rdy`; the NPU's listen sequencer runs the armed WL-01 chain, the new NPU.AVGPOOL and NPU.DETECT commands finish the network and decide (arg-max, threshold, M-of-N vote), and a keyword drives the wake request to BLK-aon. The PDM function moves from BLK-periph to BLK-afe. The S3 interface table planned a 1.024 MHz PDM clock decimated by 64 [S3]; that rate is a planning assumption of the requirements engineer, not a requirement (REQ-IF-006 fixes only the 16 kHz output), and it is not an integer division of the 64 MHz system clock (64 ÷ 1.024 = 62.5). 800 kHz is clk_sys ÷ 80, a decimation of 50 (CIC by 25, half-band by 2), and a lower pin power (72 µW against 92 µW at 1.024 MHz, `performance-model.md` A4); the choice needs a microphone with a low-power mode that accepts 800 kHz, which RISK-021 tracks.

## Consequences

- Positive: the partition matches the frozen power states (every Listening function on a block powered in Listening, `power-intent.md`); the listening current is 122.8 µA against 300 µA [S4]; the decision is bit-exact and verified like every other datapath (`golden-model.md`).
- Negative and accepted trade-offs: about 0.064 mm² of area (BLK-afe 0.06, NPU additions 0.004) out of the die's headroom; a fixed feature family; the 64 MHz RC oscillator keeps running in Listening (51.8 µW); the PDM clock pin costs 72 µW at the supply.
- Follow-ups: S5 adds BLK-afe's sub-blocks, ports, registers and clocks and the listen registers of BLK-npu; the verification plan adds an end-to-end listening loop with the core off (VP-058) and keyword accuracy with hardware features (VP-007); RISK-021 tracks the front end's feature fidelity on real speech.
- How to revisit: a model whose features the coefficient memory cannot express (then option B), or an ECO on the Listening state (option C).

## Sources

- [S1] Project file `docs/product-research/requirements/power-states.md` (SECUREIOTMCU-PR-POWER-STATES), section 1: the Listening state and its wake sources.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): listening-power tree, PDM front end and feature extraction 150 µW of 900 µW.
- [S3] Project file `docs/product-research/requirements/interfaces.md` (SECUREIOTMCU-PR-INTERFACES): PDM microphone row, a 1.024 MHz clock decimated by 64 as the requirements engineer's assumption A3.
- [S4] Project file `docs/architecture-and-plan/architecture/performance-model.md` (SECUREIOTMCU-AP-PERFORMANCE-MODEL): WL-07 derivation of the listening current at the 3.0 V supply, 368.4 µW, 122.8 µA, against REQ-PWR-003's 300 µA.
