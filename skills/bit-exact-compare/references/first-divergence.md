# The first-divergence report

When the RTL disagrees with the golden vectors, report only the first mismatch, completely. Every later mismatch usually follows from it, and a complete first report lets anyone reproduce it in one run.

## Fields

| Field | Content |
| --- | --- |
| Vector file | The project path, `model/vectors/<file>.jsonl`, as the test names it |
| Line | The 1-based line of the vector in that file |
| Element | For an array output, the first index that differs (row and column for a matrix) |
| Expected | The vector's `out` value at that element, as an integer code |
| Got | The RTL's value at that element, as the same kind of integer code, or "no valid" when the output never arrived |
| Inputs | The vector's `in` object, compact JSON (or its fields that matter, for long rows) |
| Sim time | The simulated time of the comparison, in ns (`get_sim_time(unit="ns")`) |
| Seed | cocotb's random seed (`cocotb.RANDOM_SEED`), even when the test uses no randomness |
| Run | The `RUN-` ID of the `sim` run, once recorded |

One line in the test's assertion message, in this order:

```text
first divergence: model/vectors/gemm_i8.jsonl line 8: expected 1234, got 1233; inputs {"a":[...],"b":[...]}; sim time 5230 ns; seed 1377424946
```

For an element of an array output, add it after the line: `line 8 element [2][3]`.

## Where to look, in order

1. **Stimulus packing**: signedness on the port (an 8-bit `-1` is `0xFF`), byte and nibble order of packed operands, row-major against column-major order, the order of the `in` fields.
2. **Handshake timing**: an input changed while the block was not ready, or the output was read before or after its valid cycle; open the waveform at the reported sim time.
3. **Output reading**: the wrong slice, a sign lost (`to_unsigned` on a signed output), a register sampled one cycle early.
4. **Arithmetic**: accumulator width and overflow, rounding mode (round half to even against half away from zero), saturation bounds, shift amounts of requantisation; compare with the golden function's code, not with the formula in prose.
5. **Approximation tables**: an exponent or reciprocal table in the RTL that differs from the one the golden model uses.

A difference in 4 or 5 that is intended (the RTL should do it differently) is a change to `numerics.md` and the golden model: an ECO on the documents frozen at G3, approved by the user, with new vectors. The test never absorbs it.
