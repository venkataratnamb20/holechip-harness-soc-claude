"""First-order mapping of workloads onto the CN-4K 64 x 64 weight-stationary array.

Run from the project root: ``python3 perf/mapping/ws_map.py > perf/mapping/ws-util.csv``.
The output is recorded with ``npu-perf import`` and is the basis of the
per-engine ``utilization`` overrides in ``perf/arch.toml``
(CLIENTNPUIP-AP-DESIGN-SPACE). It is an analytical mapping, not a cycle-level
simulation: it counts array cycles only.

Array model (CLIENTNPUIP-AP-MICROARCH-SPEC):

* 64 PE rows hold a K tile, 64 PE columns an N tile of the weights; one row
  of M activations enters per cycle.
* Weights load from SRAM at 1024 bits per cycle (ADR-0006): two 64-weight
  rows per cycle at INT8 (32 cycles per tile), four rows per cycle at INT4
  (16 cycles). Each PE has a shadow weight register, so the next tile loads
  while the current one computes: a tile takes ``max(M, load)`` cycles.
* The systolic skew (64 + 64 cycles) is paid once per GEMM (layer), because
  the tiles of one GEMM stream back to back.
* Spatial use of a tile is ``k_used * n_used / 4096``.
* 16-bit attention operands run as four byte passes (each a full tile pass);
  causal attention skips the tiles above the diagonal.

Utilisation of a GEMM = useful MACs / (cycles x 4096) at the mode's own rate.
"""

from __future__ import annotations

import math

ROWS = COLS = 64
SKEW = ROWS + COLS
#: Weight-tile load cycles: 1024 bits per cycle carry two INT8 or four INT4 rows.
LOAD_INT8 = ROWS // 2
LOAD_INT4 = ROWS // 4


def gemm_cycles(m: int, k: int, n: int, load: int) -> int:
    """Array cycles of an M x K x N GEMM whose weight tile loads in ``load`` cycles."""
    tiles = math.ceil(k / ROWS) * math.ceil(n / COLS)
    return tiles * max(m, load) + SKEW


def resnet50_v15(batch: int) -> list[tuple[str, int, int, int]]:
    """ResNet-50 v1.5 layers as ``(name, M, K, N)`` GEMMs (torchvision layout).

    v1.5 puts the stride of a downsampling bottleneck on its 3 x 3 convolution
    (and on the 1 x 1 shortcut).
    """
    layers = [("conv1 7x7/2", 112 * 112 * batch, 7 * 7 * 3, 64)]
    size, inplanes = 56, 64
    for stage, (planes, blocks, stride) in enumerate(
        ((64, 3, 1), (128, 4, 2), (256, 6, 2), (512, 3, 2)), 1
    ):
        for block in range(blocks):
            s = stride if block == 0 else 1
            out_size = size // s
            layers.append((f"s{stage}b{block} 1x1a", size * size * batch, inplanes, planes))
            layers.append(
                (f"s{stage}b{block} 3x3", out_size * out_size * batch, 9 * planes, planes)
            )
            layers.append(
                (f"s{stage}b{block} 1x1b", out_size * out_size * batch, planes, planes * 4)
            )
            if block == 0:
                layers.append(
                    (
                        f"s{stage}b{block} shortcut",
                        out_size * out_size * batch,
                        inplanes,
                        planes * 4,
                    )
                )
            inplanes, size = planes * 4, out_size
    layers.append(("fc", batch, 2048, 1000))
    return layers


def report(
    name: str, layers: list[tuple[str, int, int, int]], load: int, passes: int = 1
) -> tuple[float, int, int]:
    """Return ``(utilisation, useful MACs, cycles)`` of a list of GEMMs."""
    useful = sum(m * k * n for _, m, k, n in layers)
    cycles = passes * sum(gemm_cycles(m, k, n, load) for _, m, k, n in layers)
    return useful / (cycles * ROWS * COLS), useful, cycles


def transformer_prefill(tokens: int) -> list[tuple[str, int, int, int]]:
    """Linear layers of one Phi-4-mini prefill (32 layers, LM head excluded)."""
    hidden, ffn, layers = 3072, 8192, 32
    qkv = 24 * 128 + 2 * 8 * 128
    per_layer = [
        ("QKV", tokens, hidden, qkv),
        ("out", tokens, hidden, hidden),
        ("gate+up", tokens, hidden, 2 * ffn),
        ("down", tokens, ffn, hidden),
    ]
    return per_layer * layers


def attention_prefill(tokens: int) -> tuple[float, int, int]:
    """Q.K^T and P.V of one prefill in four byte passes, causal tiles skipped."""
    heads, head_dim, layers = 24, 128, 32
    useful = cycles = 0
    for block in range(math.ceil(tokens / COLS)):
        rows = min(COLS, tokens - block * COLS)
        keys = (block + 1) * COLS if block * COLS + rows < tokens else tokens
        # Q.K^T: K = head_dim, N = keys seen by this query block; P.V: K = keys, N = head_dim.
        for m, k, n in ((rows, head_dim, keys), (rows, keys, head_dim)):
            useful += m * k * n
            cycles += 4 * gemm_cycles(m, k, n, LOAD_INT8)
    useful *= heads * layers
    cycles *= heads * layers
    return useful / (cycles * ROWS * COLS), useful, cycles


def main() -> None:
    """Print one CSV row per mapped load."""
    print("load,mode,useful_gmac,array_cycles,utilisation")
    for name, layers, load in (
        ("WL-11 ResNet-50 v1.5 batch 8", resnet50_v15(8), LOAD_INT8),
        ("WL-11 ResNet-50 v1.5 batch 1", resnet50_v15(1), LOAD_INT8),
        ("WL-02 prefill linear 128 tokens", transformer_prefill(128), LOAD_INT4),
        ("WL-03 prefill linear 830 tokens", transformer_prefill(830), LOAD_INT4),
        ("WL-01 decode linear batch 1", transformer_prefill(1), LOAD_INT4),
        ("INT8 GEMV batch 1 (K=N=3072)", [("gemv", 1, 3072, 3072)], LOAD_INT8),
    ):
        util, useful, cycles = report(name, layers, load)
        mode = "INT8" if load == LOAD_INT8 else "W4A16"
        print(f"{name},{mode},{useful / 1e9:.4f},{cycles},{util:.4f}")
    for tokens in (128, 830):
        util, useful, cycles = attention_prefill(tokens)
        # Reported at the byte-pass mode's own rate (a quarter of the INT8 rate).
        label = f"WL-0{2 if tokens == 128 else 3} attention {tokens} tokens"
        print(f"{label},INT16 four byte passes,{useful / 1e9:.4f},{cycles},{4 * util:.4f}")


if __name__ == "__main__":
    main()
