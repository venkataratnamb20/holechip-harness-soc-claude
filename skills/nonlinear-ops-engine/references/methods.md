# Non-linear operators in integer hardware: methods and error bounds

Reference for the `nonlinear-ops-engine` skill. Each section names the method the golden-model template implements (`npu_golden`), the alternatives, the hardware cost drivers, and how its error bound follows. Bounds are stated in the metric the numerics table uses: `abs` (absolute, in real units), `lsb` (output least significant bits) or `rel` (relative). The measured worst cases quoted are from the template's own measurement over 20,000 to 50,000 random inputs per function (see `npu_golden/vectors.py`); a project re-measures after any change.

## 1. Error-bound bookkeeping

For an integer output `y_q` that should equal `round(f(x) * 2**F)`:

1. **Output rounding** contributes at most 0.5 LSB (round to nearest).
2. **Internal approximation** (tables, polynomials, reciprocals) contributes `|f(x) - f_hat(x)| * 2**F` LSB; propagate each stage's error through the remaining arithmetic with its sensitivity (for a product `a * b`, `|a| * err_b + |b| * err_a`).
3. **Saturation** is not accuracy: compare against a reference clipped to the same range, otherwise the clipping dominates the reported error.
4. The **bound** written in `numerics.md` is the sum of the terms, rounded up with headroom, and must be at least the measured worst case.

## 2. Softmax

**Template method** (`softmax_i8`): subtract the maximum (so every exponent is `<= 0`), compute `2**(-d * log2 e)` with `log2 e` in Q16, split the exponent into an integer part (a right shift) and a fraction looked up in a 257-entry table of `2**(-k/256)` in Q16 with linear interpolation, sum in a wide accumulator, divide once per element with round-half-up, saturate to UINT8 in units of 1/256.

**Bound** (metric `abs`, probability units):

- interpolation of `2**-u` over 256 segments: `h**2 / 8 * max|f''| = (1/256)**2 / 8 * (ln 2)**2 ≈ 9.2e-7` relative;
- table entries rounded to Q16: `2**-17` relative;
- `log2 e` rounded to Q16: relative exponent error `2e-6`, at most `3e-5` for exponents up to 16;
- output rounding: `0.5 / 256 ≈ 0.00195`;
- saturating probability 1 (256/256) to 255/256: `1/256 = 0.00390625`, the dominant term.

Measured worst case 0.00390625; bound 0.0045.

**Output width and row length.** The output LSB must stay below `1/(2 n)` for a row of `n` logits, or a uniform row rounds every probability to zero (a uniform 4096-long row in UINT8 returns all zeros; random 1152-long rows of the template datapath kept on average 0.90, 0.66 and 0.06 of their mass at 4, 6 and 7 logit fraction bits). `softmax_i8` therefore refuses rows over 127 logits. **`softmax_i8_u16`** is the same datapath with UINT16 outputs in units of 1/65536 for rows up to 32767 logits: it keeps 14 more fraction bits of each exponential (Q30) before the shift, so a long tail of small probabilities is not flushed to zero, and its row accumulator needs `ceil(log2 n) + 31` bits (43 at 4096). Its terms are those above with the output rounding at `0.5 / 65536` and saturation at `1/65536`: measured worst case `1.52588e-5` (one LSB, the saturation), bound `1.75e-5`.

**Row sum.** Each output rounds by at most half an LSB and saturation takes one more, so a row sums to one within `(n / 2 + 1) * 2**-bits` (`row_sum_tolerance`): `0.252` for UINT8 at 127 logits, `0.0313` for UINT16 at 4096. The vectors record the worst measured row-sum error against that tolerance (manifest `sum_error`, `sum_tolerance`); the template measures `0.023` and `0.0016`. A tighter tolerance needs a wider output.

**Alternatives.** A per-row output scale (the row's maximum probability stored with the row), or normalising after the probability-value product (divide the accumulated `sum(e_i v_i)` once by `sum(e_i)`), keep UINT8 storage for long rows; each needs its own golden function and vectors. I-BERT's second-order polynomial `i-exp` after a base-e range reduction (integer only, no table) [S1]; Softermax's base-2 exponent with an online running maximum, which avoids a second pass over the row [S2]; a UINT8 output scaled by 255 instead of 256 removes the saturation term but makes probability 0.5 inexact. Cost drivers: the table (257 × 17 bits), one multiplier for interpolation, the divider (or a reciprocal and a multiplier per element), and the maximum pass.

## 3. RMSNorm and LayerNorm

**Template method** (`rmsnorm_i8`, `layernorm_i8`): exact integer sums (`sum(x**2)`; LayerNorm centres without division as `c = n * x - sum(x)`), `math.isqrt` of the scaled mean square to get the root mean square in Q16, one rounded division per element, then the gain (INT8, 6 fractional bits) and, for LayerNorm, the bias in output LSBs.

**Bound** (metric `lsb`): `isqrt` truncates `rms * 2**16 >= 2**16` by less than 1, a relative error below `2**-16`, which is at most `127 * 2**-16 ≈ 0.002` LSB at full scale; output rounding adds 0.5. Measured 0.5000004 (RMSNorm) and 0.49999 (LayerNorm); bound 0.51.

**Accumulator widths:** `sum(x**2)` of n INT8 values needs `n * 2**14 < 2**31`, so n below `2**17` for INT32; LayerNorm's `sum(c**2)` grows with `n**3` and needs a 64-bit accumulator (or a two-pass mean) beyond n = 32 [A1].

**Alternatives.** A reciprocal-square-root table with one Newton–Raphson step (cheaper than a square root and a divider); I-BERT's iterative integer square root [S1]; RMSNorm drops the mean pass and suits decoder models that use it [S3].

## 4. GELU and SiLU

**Template method** (`gelu_i8`, `silu_i8`): an INT8 input has 256 values, so a 256-entry INT8 table holds `saturate(round_half_even(f(q * 2**-F_in) * 2**F_out))` for every input [S4] [S5].

**Bound** (metric `lsb`): exactly the output rounding, 0.5, where the output does not saturate. Measured 0.5; bound 0.51.

**Alternatives.** For wider inputs (INT16, FP8) a table is too large: use I-BERT's second-order polynomial for `erf` (i-GELU) [S1], the `x * sigmoid(1.702 x)` approximation of GELU [S4], or a piecewise-linear segment table; derive each bound as in section 1.

## 5. Rotary position embedding (RoPE)

**Template method** (`rope_i8`): interleaved pairs `(x[2i], x[2i+1])` rotated by `theta_i = pos * base**(-2i/d)` [S6], with `cos` and `sin` stored in Q1.14 per position and pair, one rounding shift per output, saturation to INT8.

**Bound** (metric `lsb`): output rounding 0.5, plus table rounding `2**-15` on each of two products of magnitude up to 128, so `2 * 128 * 2**-15 ≈ 0.0078`. Measured 0.5057; bound 0.52.

**Alternatives.** Compute `cos` and `sin` on the fly with CORDIC (no table, more cycles); store only the per-pair frequencies and rotate incrementally (error grows with position, so bound it at the longest context); the half-split layout used by many decoder checkpoints is a permutation of the interleaved one.

## 6. Requantisation

**Template method** (`requantize`): rescale an INT32 accumulator by a real factor stored as a 31-bit mantissa and a right shift, round half away from zero, add the zero point and saturate [S7].

**Bound** (metric `lsb`): 0.5 from rounding plus `|acc * M| * 2**-31` from the mantissa, negligible for outputs in range. Measured 0.4997; bound 0.51.

## Sources

- [S1] Kim et al., "I-BERT: Integer-only BERT Quantization", ICML 2021, https://arxiv.org/abs/2101.01321
- [S2] Stevens et al., "Softermax: Hardware/Software Co-Design of an Efficient Softmax for Transformers", DAC 2021, https://arxiv.org/abs/2103.09301
- [S3] Zhang and Sennrich, "Root Mean Square Layer Normalization", NeurIPS 2019, https://arxiv.org/abs/1910.07467
- [S4] Hendrycks and Gimpel, "Gaussian Error Linear Units (GELUs)", https://arxiv.org/abs/1606.08415
- [S5] Elfwing et al., "Sigmoid-Weighted Linear Units for Neural Network Function Approximation in Reinforcement Learning", https://arxiv.org/abs/1702.03118
- [S6] Su et al., "RoFormer: Enhanced Transformer with Rotary Position Embedding", https://arxiv.org/abs/2104.09864
- [S7] Jacob et al., "Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference", CVPR 2018, https://arxiv.org/abs/1712.05877

## Assumptions

- [A1] With INT8 inputs, `|c| = n * |x - mean| <= 255 * n`, so `sum(c**2)` reaches about `n**3 * 2**16`: INT32 holds it only up to n = 32, INT64 up to about n = 50,000.
