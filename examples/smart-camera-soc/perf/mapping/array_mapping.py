#!/usr/bin/env python3
"""Layer-by-layer mapping of YOLO11n and ResNet50 onto the SCS-1 NPU candidates.

A cycle-count model one level below the roofline engine of ``npu-perf``: it
walks every layer of the network, maps it onto a candidate MAC array and
counts the array cycles, so the per-point ``utilization`` of ``perf/arch.toml``
rests on the network's own channel counts instead of a borrowed figure.

Networks (standard library only, layer lists written out below):

* **YOLO11n at 640 x 640** from the pinned ``yolo11.yaml`` (source pack
  ``yolo11-yaml``; scale n = depth 0.50, width 0.25, max 1024 channels) and the
  module definitions of Ultralytics (Conv, C3k2, C3k, Bottleneck, SPPF, C2PSA
  with Attention and PSABlock, Detect with DFL, reg_max 16, 80 classes).
* **ResNet50-v1.5 at 224 x 224** (bottleneck stages of 3, 4, 6 and 3 blocks,
  stride on the 3 x 3 convolution as in v1.5).

Mapping models (one per candidate organisation):

* ``ws-im2col``: weight-stationary systolic array of ``rows x cols`` MACs; the
  reduction ``Cin x kh x kw`` is unrolled onto the rows, output channels onto
  the columns, output pixels stream through. Tiles are
  ``ceil(R / rows) x ceil(Cout / cols)``; each tile takes ``max(P, rows)``
  cycles (P output pixels; the next tile's weights load behind the current
  stream when ``P >= rows``) and every layer adds one ``rows + cols`` wavefront
  fill and drain. Partial sums leave the array after ``rows`` products and are
  added in INT32 at the array foot (accumulator lanes), so a long reduction is
  several row tiles.
* ``direct``: direct convolution with ``atomic_c x atomic_k`` atomics (NVDLA
  style): only the input channels unroll onto the rows, and each kernel tap is
  a separate pass, so ``kh x kw x ceil(Cin / rows) x ceil(Cout / cols)`` tiles.
* ``multi-ws``: ``cores`` independent ``rows x cols`` weight-stationary units
  (the vector-core candidate), output-channel tiles shared round-robin.

Depthwise convolutions, softmax, the activation tables, pooling, upsample and
concatenation are not array work: the vector unit and the post-processing unit
run them, and the script reports their operation counts separately.

Run: ``python3 perf/mapping/array_mapping.py --out perf/mapping/array-mapping.json``
(prints a summary; the JSON holds every layer). Record the result with
``npu-perf import --tool array-mapping``.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

WIDTH, MAX_CH = 0.25, 1024  # yolo11.yaml scale n: [0.50, 0.25, 1024]
REG_MAX, CLASSES = 16, 80  # Detect defaults; nc: 80 in yolo11.yaml
#: Requantisation lanes of the post-processing unit: a layer whose finished
#: outputs leave the array faster than this per cycle is throttled by the PPU.
PPU_LANES = 16


@dataclass(frozen=True)
class Layer:
    """One operator of a network.

    Attributes:
        net: Network name.
        name: Layer label (yaml index and module part).
        kind: ``conv``, ``dwconv`` or ``gemm``.
        cin: Input channels per group (reduction channels).
        cout: Output channels (or GEMM N).
        k: Kernel size (1 for a GEMM).
        pixels: Output pixels per channel (or GEMM M, rows streamed).
        reduction: Dot-product length (``cin x k x k``, or GEMM K).
        macs: Multiply-accumulates.
    """

    net: str
    name: str
    kind: str
    cin: int
    cout: int
    k: int
    pixels: int
    reduction: int
    macs: int


def ch(channels: int) -> int:
    """YOLO11n channel count: ``make_divisible(min(c, max) * width, 8)``."""
    return int(math.ceil(min(channels, MAX_CH) * WIDTH / 8) * 8)


def conv(net: str, name: str, cin: int, cout: int, k: int, hw: int, groups: int = 1) -> Layer:
    """A convolution producing ``hw x hw`` outputs."""
    per_group = cin // groups
    kind = "dwconv" if groups == cin and groups > 1 else "conv"
    reduction = per_group * k * k
    return Layer(
        net, name, kind, per_group, cout, k, hw * hw, reduction, hw * hw * cout * reduction
    )


def gemm(net: str, name: str, m: int, k: int, n: int) -> Layer:
    """An ``M x K`` by ``K x N`` matrix product (M rows stream through the array)."""
    return Layer(net, name, "gemm", k, n, 1, m, k, m * k * n)


def bottleneck(tag: str, c1: int, c2: int, e: float, hw: int) -> Iterator[Layer]:
    """Ultralytics Bottleneck(c1, c2, k=(3, 3), e): two 3 x 3 convolutions."""
    hidden = int(c2 * e)
    yield conv("yolo11n", f"{tag}.cv1", c1, hidden, 3, hw)
    yield conv("yolo11n", f"{tag}.cv2", hidden, c2, 3, hw)


def c3k(tag: str, c1: int, c2: int, hw: int, n: int = 2) -> Iterator[Layer]:
    """Ultralytics C3k(c1, c2, n=2, e=0.5, k=3): C3 with Bottleneck(e=1.0) blocks."""
    hidden = int(c2 * 0.5)
    yield conv("yolo11n", f"{tag}.cv1", c1, hidden, 1, hw)
    yield conv("yolo11n", f"{tag}.cv2", c1, hidden, 1, hw)
    for i in range(n):
        yield from bottleneck(f"{tag}.m{i}", hidden, hidden, 1.0, hw)
    yield conv("yolo11n", f"{tag}.cv3", 2 * hidden, c2, 1, hw)


def c3k2(tag: str, c1: int, c2: int, use_c3k: bool, e: float, hw: int) -> Iterator[Layer]:
    """Ultralytics C3k2(c1, c2, n=1, c3k, e): C2f with one Bottleneck or C3k block."""
    hidden = int(c2 * e)
    yield conv("yolo11n", f"{tag}.cv1", c1, 2 * hidden, 1, hw)
    if use_c3k:
        yield from c3k(f"{tag}.m0", hidden, hidden, hw)
    else:
        yield from bottleneck(f"{tag}.m0", hidden, hidden, 0.5, hw)
    yield conv("yolo11n", f"{tag}.cv2", 3 * hidden, c2, 1, hw)


def c2psa(tag: str, c1: int, hw: int) -> Iterator[Layer]:
    """Ultralytics C2PSA(c1, c1, n=1): one PSABlock with 2-head attention."""
    c = int(c1 * 0.5)
    heads = c // 64
    head_dim, key_dim = c // heads, int(c // heads * 0.5)
    tokens = hw * hw
    yield conv("yolo11n", f"{tag}.cv1", c1, 2 * c, 1, hw)
    yield conv("yolo11n", f"{tag}.attn.qkv", c, c + 2 * key_dim * heads, 1, hw)
    for h in range(heads):
        yield gemm("yolo11n", f"{tag}.attn.qk{h}", tokens, key_dim, tokens)
        yield gemm("yolo11n", f"{tag}.attn.av{h}", tokens, tokens, head_dim)
    yield conv("yolo11n", f"{tag}.attn.pe", c, c, 3, hw, groups=c)
    yield conv("yolo11n", f"{tag}.attn.proj", c, c, 1, hw)
    yield conv("yolo11n", f"{tag}.ffn.0", c, 2 * c, 1, hw)
    yield conv("yolo11n", f"{tag}.ffn.1", 2 * c, c, 1, hw)
    yield conv("yolo11n", f"{tag}.cv2", 2 * c, c1, 1, hw)


def detect(levels: tuple[tuple[int, int], ...]) -> Iterator[Layer]:
    """Ultralytics Detect (YOLO11 head): box branch cv2, class branch cv3 with DWConv."""
    c2 = max(16, levels[0][0] // 4, REG_MAX * 4)
    c3 = max(levels[0][0], min(CLASSES, 100))
    for i, (x, hw) in enumerate(levels):
        tag = f"23.det{i}"
        yield conv("yolo11n", f"{tag}.cv2.0", x, c2, 3, hw)
        yield conv("yolo11n", f"{tag}.cv2.1", c2, c2, 3, hw)
        yield conv("yolo11n", f"{tag}.cv2.2", c2, 4 * REG_MAX, 1, hw)
        yield conv("yolo11n", f"{tag}.cv3.0dw", x, x, 3, hw, groups=x)
        yield conv("yolo11n", f"{tag}.cv3.0pw", x, c3, 1, hw)
        yield conv("yolo11n", f"{tag}.cv3.1dw", c3, c3, 3, hw, groups=c3)
        yield conv("yolo11n", f"{tag}.cv3.1pw", c3, c3, 1, hw)
        yield conv("yolo11n", f"{tag}.cv3.2", c3, CLASSES, 1, hw)


def yolo11n() -> list[Layer]:
    """Every convolution and matrix product of YOLO11n at 640 x 640."""
    n = "yolo11n"
    layers = [
        conv(n, "0", 3, ch(64), 3, 320),
        conv(n, "1", ch(64), ch(128), 3, 160),
        *c3k2("2", ch(128), ch(256), False, 0.25, 160),
        conv(n, "3", ch(256), ch(256), 3, 80),
        *c3k2("4", ch(256), ch(512), False, 0.25, 80),
        conv(n, "5", ch(512), ch(512), 3, 40),
        *c3k2("6", ch(512), ch(512), True, 0.5, 40),
        conv(n, "7", ch(512), ch(1024), 3, 20),
        *c3k2("8", ch(1024), ch(1024), True, 0.5, 20),
        conv(n, "9.cv1", ch(1024), ch(1024) // 2, 1, 20),
        conv(n, "9.cv2", ch(1024) // 2 * 4, ch(1024), 1, 20),
        *c2psa("10", ch(1024), 20),
        *c3k2("13", ch(1024) + ch(512), ch(512), False, 0.5, 40),
        *c3k2("16", ch(512) + ch(512), ch(256), False, 0.5, 80),
        conv(n, "17", ch(256), ch(256), 3, 40),
        *c3k2("19", ch(256) + ch(512), ch(512), False, 0.5, 40),
        conv(n, "20", ch(512), ch(512), 3, 20),
        *c3k2("22", ch(512) + ch(1024), ch(1024), True, 0.5, 20),
        *detect(((ch(256), 80), (ch(512), 40), (ch(1024), 20))),
    ]
    return layers


def resnet50() -> list[Layer]:
    """Every convolution and the classifier of ResNet50-v1.5 at 224 x 224."""
    n = "resnet50"
    layers = [conv(n, "conv1", 3, 64, 7, 112)]
    cin, hw = 64, 56
    for stage, (blocks, width) in enumerate(((3, 64), (4, 128), (6, 256), (3, 512)), start=1):
        for b in range(blocks):
            out_hw = hw // 2 if (b == 0 and stage > 1) else hw
            tag = f"layer{stage}.{b}"
            layers.append(conv(n, f"{tag}.conv1", cin, width, 1, hw))
            layers.append(conv(n, f"{tag}.conv2", width, width, 3, out_hw))
            layers.append(conv(n, f"{tag}.conv3", width, 4 * width, 1, out_hw))
            if b == 0:
                layers.append(conv(n, f"{tag}.down", cin, 4 * width, 1, out_hw))
            cin, hw = 4 * width, out_hw
    layers.append(gemm(n, "fc", 1, 2048, 1000))
    return layers


def tile_cycles(layer: Layer, rows: int, cols: int, mapping: str) -> tuple[int, int]:
    """Return ``(tiles, cycles)`` of one array layer under a mapping."""
    if mapping == "direct" and layer.kind == "conv":
        tiles = layer.k * layer.k * math.ceil(layer.cin / rows) * math.ceil(layer.cout / cols)
    else:
        tiles = math.ceil(layer.reduction / rows) * math.ceil(layer.cout / cols)
    return tiles, tiles * max(layer.pixels, rows) + rows + cols


@dataclass(frozen=True)
class Design:
    """A candidate array organisation.

    Attributes:
        name: Label.
        point: Design point it informs.
        mapping: ``ws-im2col``, ``direct`` or ``multi-ws``.
        rows: Array rows (reduction lanes).
        cols: Array columns (output channels).
        cores: Independent units (``multi-ws``), else 1.
    """

    name: str
    point: str
    mapping: str
    rows: int
    cols: int
    cores: int = 1


DESIGNS = (
    Design("ws-im2col 32x32", "DP-02, DP-03, DP-06", "ws-im2col", 32, 32),
    Design("ws-im2col 64x16", "DP-02 (alternative shape)", "ws-im2col", 64, 16),
    Design("ws-im2col 16x64", "DP-02 (alternative shape)", "ws-im2col", 16, 64),
    Design("direct 32x32", "DP-01", "direct", 32, 32),
    Design("multi-ws 3 x 16x16", "DP-05", "multi-ws", 16, 16, 3),
    Design("multi-ws 4 x 16x16", "DP-08", "multi-ws", 16, 16, 4),
)


def evaluate(design: Design, layers: list[Layer]) -> dict:
    """Map every array layer of a network; return cycles and utilisation."""
    macs_per_cycle = design.rows * design.cols * design.cores
    array = [layer for layer in layers if layer.kind != "dwconv"]
    rows = []
    total = 0
    for layer in array:
        tiles, cycles = tile_cycles(layer, design.rows, design.cols, design.mapping)
        if design.cores > 1:
            cycles = math.ceil(tiles / design.cores) * max(layer.pixels, design.rows)
            cycles += design.rows + design.cols
        total += cycles
        rows.append(
            {
                "layer": layer.name,
                "tiles": tiles,
                "cycles": cycles,
                "utilization": round(layer.macs / (macs_per_cycle * cycles), 4),
                "outputs_per_cycle": round(layer.pixels * layer.cout / cycles, 3),
            }
        )
    macs = sum(layer.macs for layer in array)
    outputs = sum(layer.pixels * layer.cout for layer in array)
    busy = sum(r["cycles"] for r in rows if r["outputs_per_cycle"] > PPU_LANES)
    return {
        "design": design.name,
        "point": design.point,
        "macs_per_cycle": macs_per_cycle,
        "array_macs": macs,
        "cycles": total,
        "utilization": round(macs / (macs_per_cycle * total), 4),
        "outputs_per_cycle": round(outputs / total, 3),
        "cycles_above_ppu_lanes": busy,
        "layers": rows,
    }


def summary(layers: list[Layer]) -> dict:
    """MAC totals of a network split by where they run."""
    by_kind: dict[str, int] = {}
    for layer in layers:
        by_kind[layer.kind] = by_kind.get(layer.kind, 0) + layer.macs
    convs = [layer for layer in layers if layer.kind == "conv"]
    gemms = [layer for layer in layers if layer.kind == "gemm"]
    return {
        "macs": sum(by_kind.values()),
        "gop": round(2 * sum(by_kind.values()) / 1e9, 4),
        "macs_by_kind": by_kind,
        "longest_conv_reduction": max(layer.reduction for layer in convs),
        "longest_gemm_reduction": max((layer.reduction for layer in gemms), default=0),
        "layers": len(layers),
    }


def run() -> dict:
    """Evaluate every design on both networks."""
    nets = {"yolo11n": yolo11n(), "resnet50": resnet50()}
    return {
        "tool": "array-mapping",
        "networks": {
            name: {
                "summary": summary(layers),
                "layers": [asdict(layer) for layer in layers],
                "designs": [evaluate(d, layers) for d in DESIGNS],
            }
            for name, layers in nets.items()
        },
    }


def main() -> int:
    """Write the JSON result and print a summary."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="perf/mapping/array-mapping.json")
    args = parser.parse_args()
    result = run()
    Path(args.out).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for name, net in result["networks"].items():
        s = net["summary"]
        print(
            f"{name}: {s['macs'] / 1e9:.4f} GMAC ({s['gop']} GOP), by kind {s['macs_by_kind']}, "
            f"longest conv reduction {s['longest_conv_reduction']}, "
            f"longest GEMM reduction {s['longest_gemm_reduction']}"
        )
        for d in net["designs"]:
            print(
                f"  {d['design']:22s} cycles {d['cycles']:>10,d}  utilization {d['utilization']}"
                f"  outputs/cycle {d['outputs_per_cycle']}  cycles above {PPU_LANES} lanes "
                f"{d['cycles_above_ppu_lanes']:,d}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
