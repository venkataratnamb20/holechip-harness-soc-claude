# Open-source IP landscape: open NPUs and open SoCs as competitors

Reference for the `datasheet-mining` skill. Compiled 2026-12-13. This file lists **open-source IP competitors**: freely licensed accelerator and SoC designs that a buyer can adopt instead of licensing or buying ours. Names, licences and URLs only, no figures: fetch the repository or datasheet in your own run.

> **Eval note.** The plugin's eval harness uses several of these designs as blind targets (`evals/socs/`), so it withholds this file in blind runs. Do not copy entries from here into `seed-landscape.md`.

## When to use it

- The product is licensable or open IP, or a pilot tile, and open designs are the realistic alternative for the buyer.
- The program compares its micro-architecture with a published open design.
- A non-ML SoC (for example a secure microcontroller) competes with an open root of trust.

## Open NPUs and accelerator generators

| Project | Kind | Licence (as stated by the project) | Source |
| --- | --- | --- | --- |
| Coral NPU | RISC-V NPU IP with scalar, vector and matrix engines | Apache-2.0 | https://github.com/google-coral/coralnpu ; datasheet https://developers.google.com/coral/guides/hardware/datasheet |
| NVDLA | Configurable inference accelerator (several configurations) | NVIDIA Open NVDLA License | https://nvdla.org/ ; hardware https://github.com/nvdla/hw |
| Gemmini | Systolic-array accelerator generator for Chipyard | BSD-3-Clause | https://github.com/ucb-bar/gemmini |
| VTA | Versatile Tensor Accelerator, the TVM hardware back end | Apache-2.0 | https://github.com/apache/tvm-vta |

Related commercial product of the same family: Google Coral Edge TPU module, https://www.coral.ai/static/files/Coral-Accelerator-Module-datasheet.pdf. It is listed here, not in the seed list, so a blind run on Coral NPU does not see the family.

## Open SoCs (non-ML and security adaptations)

| Project | Kind | Licence (as stated by the project) | Source |
| --- | --- | --- | --- |
| OpenTitan (Earl Grey) | Open silicon root of trust | Apache-2.0 | https://opentitan.org/book/hw ; https://github.com/lowRISC/opentitan |
| Croc | Small RISC-V teaching SoC from the PULP platform | Solderpad Hardware License 0.51 (hardware), Apache-2.0 (software) | https://github.com/pulp-platform/croc |

## How to record an open design

1. **One row per configuration you compare**: name it in Product in parentheses (`Gemmini (16x16 INT8)`); the ID may omit it (`COMP-ucb-bar-gemmini`) or add a short suffix (`COMP-ucb-bar-gemmini-16x16`). `competitors.py lint` accepts both.
2. **A generator is not a product**: Process, Power and Peak TOPS depend on the configuration, clock and process someone chose. Quote a published implementation (paper, tape-out report) and cite it; otherwise write `n/a`, or derive Peak TOPS from MACs and clock with an `[A#]` tag.
3. **Confidence**: the repository or official documentation with stated configuration and conditions can be High; a paper's measured silicon can be High; numbers re-derived by you are Low.
4. **As-of projects**: use the release or tag that existed on the project's `as_of` date, and cite its date.

Repository URLs and licences were taken from the plugin's eval-corpus metadata (`evals/socs/*/ground_truth.toml`, each cited there) and checked for NVDLA, Gemmini and OpenTitan on 2026-12-13.
