# ADR-0012: Secure-domain area growth and warm restore of the secure session after sleep

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect, rtl-designer; to be accepted by the example's product owner at G4
- Stage: S5 (rework after the independent architecture review)
- Related: REQ-AREA-002, REQ-MEM-005, REQ-SEC-003, REQ-SEC-004, REQ-PWR-004, BLK-sec-core, BLK-crypto, BLK-otp-lc, BLK-aon, RISK-018

## Context

The S3 production area tree gives the whole secure subsystem 0.25 mm² [S1]. Splitting it in S5 gave 0.40 mm²: the masked AES alone is about 136 kGE [S2], and the big-number engine with its memories about 0.124 mm². Version 0.1 of the block budget absorbed the growth in silence and the S4 model kept the S3 figure (review G4-H6). Separately, PD_SEC is off in Listening and Sleep, so the secure core reboots from ROM on every wake, and link session keys, which never leave the secure domain, were lost at every sleep (review G4-H5).

## Decision

1. **Area.** The secure domain is budgeted at 0.40 mm² (BLK-sec-core 0.10, BLK-crypto 0.26 with GHASH, BLK-otp-lc 0.04), 0.15 mm² over its S3 leaf, paid from the die's 10 % margin and the other leaves' slack: the production leaves total 4.446 mm² against 4.5 available (`block-budget.md`), and the S4 model carries the same areas (`perf/arch.toml`, RUN-66408c2f42). The S3 die cap of 5.0 mm² is unchanged; the die estimate is 4.82 mm² (`pd-plan.md`).
2. **Warm restore.** Before PD_SEC powers down, the application domain sends MBX.SUSPEND; the secure core wraps its session keys and counters with AES-256-GCM under a key-wrapping key read from OTP into a blob in the retained SRAM bank, with a counter from the secure always-on registers of BLK-aon as associated data, and stores the blob's address there. On power-up the boot ROM sees the warm flag, skips the image verification (the NVM is writable only through the secure core, which re-verifies before any update), re-reads the key-wrapping key and unwraps the blob; a failed tag or a stale counter falls back to a cold boot, and the link re-pairs.

## Consequences

- The area growth is visible in the model and the budget; the die keeps 0.18 mm² (3.6 %) of headroom under its cap, below the 10 % the S3 margin intended (RISK-018).
- Warm restore takes about 79 µs after PD_SEC's supply ramps [A1], hidden behind the 32 MHz crystal's start-up, which every radio event waits for anyway; the application core runs within the 40 µs sleep exit without waiting for the secure domain.
- An application-domain attacker can corrupt or replay the blob but not read or forge it: corruption or replay costs a re-pairing, never a key (REQ-SEC-003).

## Assumptions

- [A1] Warm restore: 15 µs of supply ramp (the S3 sleep-exit leaf [S1]), about 1,600 ROM cycles at 32 MHz (50 µs) for the warm path, 8 OTP word reads at about 1 µs each, and the unwrap of a 64-byte blob with AES-256-GCM (4 counter blocks, the tag block and 4 GHASH steps, about 6 masked AES-256 operations of 72 cycles at 64 MHz, 6.75 µs): about 79.75 µs, taken as 79 µs. Estimates; VP-059 measures it.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): secure subsystem area leaf 0.25 mm²; sleep-exit PMU ramp 15 µs.
- [S2] lowRISC, OpenTitan AES theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md, source pack `opentitan-aes` (about 136 kGE with masking; 72 cycles per masked AES-256 block), accessed 2026-12-16.
