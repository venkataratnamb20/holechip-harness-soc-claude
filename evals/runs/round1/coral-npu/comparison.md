# Comparison: coral-npu run vs ground truth

Run: `evals/runs/round1/coral-npu` (blind brief "Project Wren", concept year 2025). Ground truth: `evals/socs/coral-npu/ground_truth.toml` (Coral NPU base design), read only after G2 was recorded. The evaluator recognised the brief as Google's Coral NPU while reading it; the spec was derived from the brief, the research listed in each file and the skills' methods, and that recognition is declared in findings.md (F-01).

Verdicts: match (same value or same qualitative choice), within 2x (numeric, factor ≤ 2), off (numeric factor > 2 or a different qualitative choice), missing (no SPEC row or decision covers it), n/a (not comparable at S3).

| GT category | GT parameter | GT value + unit | our SPEC row | our value | verdict | reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | Matrix engine MACs per cycle | 256 MACs/cycle (8-bit) | SPEC-003 | 256 MACs/cycle INT8 | match | Derived from the WL-09 prefill need, 30% utilisation and glasses headroom (SRS A1) |
| Compute | Matrix engine geometry | N=8, M=8, K=4 | — | not specified | missing | Array geometry is S4 micro-architecture; no skill asks for it at S3 |
| Compute | Performance class | 512 GOPS | SPEC-002 | >= 256 GOPS at 500 MHz | within 2x | Same MAC count; we assumed 500 MHz at a 22 nm-class node instead of about 1 GHz |
| Compute | Instruction set | RV32IMF + RVV 1.0 (Zve32x/f), Zicsr, Zifencei, Zbb | SPEC-001 | RV32IMF with the standard vector extension | match | Brief named RISC-V standard extensions; we did not pick the Zve32 profile or Zbb |
| Compute | Pipeline and dispatch | 4-stage; 4-way scalar, 2-way vector | — | not specified | missing | Micro-architecture, outside S3 |
| Compute | Vector length | 128 bits (VLEN) | — | not specified | missing | Neither SRS nor spec sheet fixes VLEN; the target-spec-sheet NPU template has no vector-unit row |
| Numerics | Supported data types | int8, int16, FP32, FP16, BF16 | SPEC-010 | INT8, INT4 weights, FP32 scalar | off | INT8 and FP32 match; INT4 added and int16, FP16, BF16 missed (LLM-style numerics from the workload skill) |
| Numerics | Accumulator width | 32 bits | SPEC-010 | 32-bit accumulation | match | Standard choice for INT8 dot products |
| Memory | Instruction TCM (default) | 8 KB | SPEC-016 | >= 32 KB | off | 4x larger; sized for the runtime plus compiled programs without a measured footprint |
| Memory | Data TCM (default) | 32 KB | SPEC-015 | >= 512 KB | off | 16x larger; we chose to hold the largest `Must` model (325 KB) locally; the real design streams over AXI |
| Memory | TCM highmem option | up to 1 MB ITCM / 1 MB DTCM | SPEC-015, SPEC-016 | 512 KB + 32 KB base | within 2x | Our base equals their large option, not their default |
| Interfaces | System interconnect | dual AXI4 128-bit (manager, subordinate) | SPEC-018, SPEC-019 | AXI4 manager 128-bit; AXI4 subordinate 32-bit | match | Same protocol and roles; subordinate width differs |
| Interfaces | Alternative interconnect | TileLink-UL | ADR-0003 | TileLink considered and rejected | missing | Not offered as a variant |
| Power | Power class of base design | a few milliwatts | SPEC-023 | <= 100 mW at full matrix utilisation | off | We specified peak active power, not the always-on class; our always-on energy rows (SPEC-021) imply microwatts average |
| Power | Power management | WFI clock gating | SPEC-025 | clock-gated idle state, <= 1 mW | match | Same mechanism class (clock gating between runs) |
| Debug | Debug infrastructure | JTAG TAP with GDB | SPEC-038 | RISC-V external debug over IEEE 1149.1 | match | Same |
| Software | Compilers and frameworks | IREE, TFLM, MLIR; TF, JAX, PyTorch | SPEC-033 | upstream GCC/LLVM; MLIR-based compiler importing TFLite, JAX, PyTorch | match | TFLM not named |
| Security | Memory safety | CHERI being designed | SPEC-035 | PMP plus capability-based memory-safety option | match | Same intent and same status (option, not mandatory) |
| Process | Reference implementation nodes | GF 22FDX and TSMC advanced nodes | SPEC-029 | 22 nm-class low-power reference node | match | 22FDX is a 22 nm-class low-power node |
| Process | Open-source flow PDK | ASAP7 predictive | SPEC-501 | IHP SG13G2 pilot die | off | The harness forces an open-PDK pilot on one of three real PDKs; the project used a predictive 7 nm flow |
| Clock | Target clock, ASAP7 flow (WIP) | 200 MHz | SPEC-032 | >= 500 MHz at 22 nm-class | off | 2.5x; different node and a work-in-progress flow number |
| Area | Footprint, ASAP7 flow (WIP) | 441.5 x 441.5 µm (about 0.19 mm2) | SPEC-031 | <= 1.5 mm2 at 22 nm-class incl. 544 KB memories | off | About 7.7x; our large TCMs and node dominate |

Verdict counts (22 rows): match 9, within 2x 2, off 7, missing 4, n/a 0.

## Which skill caused each miss

- **Data and instruction TCM (off, 16x and 4x).** The `system-requirements-spec` area patterns (MEM: "Model capacity: hold all weights on chip" for the pilot, DRAM bandwidth for production) and the workload catalogue's sizing step frame memory as "does the model fit"; nothing in `ppa-budget`, `system-requirements-spec` or `target-spec-sheet` asks whether an IP block should keep weights local or stream them from SoC memory through its AXI manager, or asks for a minimum and a configurable range. The chief-architect choice was ours, but the skills gave no prompt to size TCMs from the always-on working set rather than the largest model.
- **Power class (off).** `target-spec-sheet` and `ppa-budget` root the power tree in peak active power, and the `power-state-spec` reference is PCIe and module oriented (D0, D3, LTR). No skill asks for an average always-on power class, the figure of merit the brief names.
- **Numerics (off).** `nlp-workload-catalogue` and its template anchor production numerics on "INT4 weights, INT8 activations" (LLM strawman), which pulled INT4 into a wearable NPU and gave no prompt for int16 audio front ends or FP16/BF16 for transformer non-linear operators.
- **Process, clock, area of the open flow (off).** `init`, `shuttle-selection` and the SRS PROC patterns force a pilot on IHP SG13G2, gf180mcu or sky130. An IP project whose open flow targets a predictive PDK, or no tapeout at all, has no option; the clock and area rows then compare a 22 nm-class target with a WIP ASAP7 flow number, which is partly n/a.
- **Micro-architecture (missing).** Geometry, pipeline and VLEN are S4 items; the `target-spec-sheet` NPU template has no row for vector length or configuration parameters, unlike its non-NPU reference that lists pipeline under Compute.
- **Performance class (within 2x).** Same MAC count; the 2x gap is the clock assumption. The SRS area patterns give no guidance on typical clocks for always-on designs at modern nodes, so the chief architect's 500 MHz assumption stands untested.
