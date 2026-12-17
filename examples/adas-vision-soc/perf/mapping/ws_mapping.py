"""Layer-by-layer weight-stationary mapping of the AVS-1 networks (standard library only).

An analytical model of a weight-stationary systolic array in the manner of
SCALE-Sim's WS dataflow, written for the S4 sizing of the AVS-1 CNN engine
(ADASVISIONSOC-AP-DESIGN-SPACE). For each convolution or fully connected layer
of the networks in ``perf/model.toml`` it counts the array cycles on an
``R x C`` array (R rows reduce over ``Cin x kh x kw``, C columns hold output
channels) and reports the mapping utilisation, the useful MACs over
``cycles x R x C``.

Model, per layer:

* ``K = Cin x kh x kw`` (reduction), ``N = Cout``, ``P = Hout x Wout``.
* The loop order is column fold outer, position chunk, row fold inner: one
  column fold's weights (``K x C`` bytes, at most 4608 x 64 = 288 KiB here)
  stay in the 512 KiB weight cache while every position chunk streams, so
  DRAM reads each weight once; the partial sums of one chunk of ``D``
  positions wait in the accumulator buffer (``D x C`` INT32) across the
  ``ceil(K / R)`` row folds.
* Each (column fold, chunk, row fold) tile streams ``max(chunk, R)`` cycles:
  weights are double buffered and switched row by row (diagonally), so a
  tile's ``R``-cycle weight load hides behind the previous tile's stream when
  the chunk is at least ``R`` positions long; a shorter chunk waits for it.
* Each layer pays ``R + C`` cycles of pipeline fill and drain once.
* Element-wise work (residual add, concatenation requantisation, pooling,
  nearest upsampling, space-to-depth, arg-max) runs on the vector DSP and is
  counted separately in elements; ReLU, SiLU and sigmoid are applied at the
  array's write-back.

The networks are built from the pinned sources named in each builder. The MAC
totals are checked against the published figures (``--check``).

Usage (from the project root)::

    python3 perf/mapping/ws_mapping.py --out perf/mapping/ws-mapping.json
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

#: Array shapes evaluated: (rows, columns).
SHAPES: tuple[tuple[int, int], ...] = (
    (64, 32),
    (64, 40),
    (64, 48),
    (64, 64),
    (32, 128),
    (128, 32),
    (128, 64),
)
#: Accumulator depths evaluated (positions per accumulator bank).
DEPTHS: tuple[int, ...] = (64, 128, 256, 512)
#: The selected accumulator depth.
DEPTH = 256


@dataclass(frozen=True)
class Layer:
    """One convolution (``k x k``) or fully connected layer (``k = 1``, one position)."""

    name: str
    cin: int
    cout: int
    k: int
    hout: int
    wout: int

    @property
    def reduction(self) -> int:
        """Return ``Cin x kh x kw``."""
        return self.cin * self.k * self.k

    @property
    def positions(self) -> int:
        """Return ``Hout x Wout``."""
        return self.hout * self.wout

    @property
    def macs(self) -> int:
        """Return the layer's multiply-accumulates."""
        return self.reduction * self.cout * self.positions

    @property
    def weight_bytes(self) -> int:
        """Return the INT8 weight bytes."""
        return self.reduction * self.cout


@dataclass(frozen=True)
class Vec:
    """Element-wise work on the vector DSP: ``elements`` outputs of ``window`` inputs each."""

    name: str
    kind: str
    elements: int
    window: int = 1


@dataclass
class Net:
    """A network as a list of array layers and vector-DSP work."""

    name: str
    layers: list[Layer] = field(default_factory=list)
    vec: list[Vec] = field(default_factory=list)

    def conv(self, name: str, cin: int, cout: int, k: int, hw: tuple[int, int]) -> None:
        """Add a convolution whose output is ``hw``."""
        self.layers.append(Layer(name, cin, cout, k, hw[0], hw[1]))

    def fc(self, name: str, cin: int, cout: int) -> None:
        """Add a fully connected layer (one position)."""
        self.layers.append(Layer(name, cin, cout, 1, 1, 1))

    def work(self, name: str, kind: str, elements: int, window: int = 1) -> None:
        """Add vector-DSP work."""
        self.vec.append(Vec(name, kind, elements, window))


def out_size(size: int, k: int, stride: int, pad: int) -> int:
    """Return one output dimension of a convolution or pooling window."""
    return (size + 2 * pad - k) // stride + 1


# --------------------------------------------------------------------------
# YOLOX-S (yolox-darknet-0-3-0, yolox-network-blocks-0-3-0, yolox-pafpn,
# yolox-yolo-head-0-3-0, yolox-s-exp: depth 0.33, width 0.50; 80 classes)
# --------------------------------------------------------------------------


def _csp(net: Net, name: str, cin: int, cout: int, n: int, shortcut: bool, hw: tuple[int, int]):
    """CSPLayer: two 1x1 to hidden, n bottlenecks (1x1, 3x3), concat, 1x1 out."""
    hid = cout // 2
    h, w = hw
    net.conv(f"{name}.conv1", cin, hid, 1, hw)
    net.conv(f"{name}.conv2", cin, hid, 1, hw)
    for i in range(n):
        net.conv(f"{name}.m{i}.conv1", hid, hid, 1, hw)
        net.conv(f"{name}.m{i}.conv2", hid, hid, 3, hw)
        if shortcut:
            net.work(f"{name}.m{i}.add", "add", h * w * hid, 2)
    net.work(f"{name}.concat", "concat", h * w * 2 * hid)
    net.conv(f"{name}.conv3", 2 * hid, cout, 1, hw)


def yolox_s(size: int = 640, classes: int = 80) -> Net:
    """YOLOX-S at ``size x size``: Focus stem, CSPDarknet, PAFPN and decoupled head."""
    net = Net("WL-01 YOLOX-S 640")
    h = size // 2
    net.work("stem.focus", "space-to-depth", h * h * 12)
    net.conv("stem.conv", 12, 32, 3, (h, h))
    chans = 32
    widths = {"dark2": (64, 1, True), "dark3": (128, 3, True), "dark4": (256, 3, True)}
    feats = {}
    for stage, (cout, n, short) in widths.items():
        h = out_size(h, 3, 2, 1)
        net.conv(f"{stage}.down", chans, cout, 3, (h, h))
        _csp(net, f"{stage}.csp", cout, cout, n, short, (h, h))
        chans = cout
        feats[stage] = (h, cout)
    h = out_size(h, 3, 2, 1)
    net.conv("dark5.down", 256, 512, 3, (h, h))
    net.conv("dark5.spp.conv1", 512, 256, 1, (h, h))
    for ks in (5, 9, 13):
        net.work(f"dark5.spp.pool{ks}", "pool", h * h * 256, ks * ks)
    net.work("dark5.spp.concat", "concat", h * h * 1024)
    net.conv("dark5.spp.conv2", 1024, 512, 1, (h, h))
    _csp(net, "dark5.csp", 512, 512, 1, False, (h, h))
    h3, _ = feats["dark3"]
    h4, _ = feats["dark4"]
    h5 = h
    net.conv("pafpn.lateral_conv0", 512, 256, 1, (h5, h5))
    net.work("pafpn.up0", "upsample", h4 * h4 * 256)
    net.work("pafpn.cat0", "concat", h4 * h4 * 512)
    _csp(net, "pafpn.C3_p4", 512, 256, 1, False, (h4, h4))
    net.conv("pafpn.reduce_conv1", 256, 128, 1, (h4, h4))
    net.work("pafpn.up1", "upsample", h3 * h3 * 128)
    net.work("pafpn.cat1", "concat", h3 * h3 * 256)
    _csp(net, "pafpn.C3_p3", 256, 128, 1, False, (h3, h3))
    net.conv("pafpn.bu_conv2", 128, 128, 3, (h4, h4))
    net.work("pafpn.cat2", "concat", h4 * h4 * 256)
    _csp(net, "pafpn.C3_n3", 256, 256, 1, False, (h4, h4))
    net.conv("pafpn.bu_conv1", 256, 256, 3, (h5, h5))
    net.work("pafpn.cat3", "concat", h5 * h5 * 512)
    _csp(net, "pafpn.C3_n4", 512, 512, 1, False, (h5, h5))
    for level, (hh, cin) in enumerate(((h3, 128), (h4, 256), (h5, 512))):
        hw = (hh, hh)
        net.conv(f"head{level}.stem", cin, 128, 1, hw)
        for branch in ("cls", "reg"):
            net.conv(f"head{level}.{branch}_conv0", 128, 128, 3, hw)
            net.conv(f"head{level}.{branch}_conv1", 128, 128, 3, hw)
        net.conv(f"head{level}.cls_pred", 128, classes, 1, hw)
        net.conv(f"head{level}.reg_pred", 128, 4, 1, hw)
        net.conv(f"head{level}.obj_pred", 128, 1, 1, hw)
        net.work(f"head{level}.concat", "concat", hh * hh * (classes + 5))
    return net


# --------------------------------------------------------------------------
# ResNet (torchvision-resnet: BasicBlock [2, 2, 2, 2]; Bottleneck [3, 4, 6, 3],
# stride on the 3x3 convolution, v1.5)
# --------------------------------------------------------------------------


def _stem(net: Net, h: int, w: int) -> tuple[int, int]:
    """7x7/2 convolution and the 3x3/2 max pool with padding 1."""
    h, w = out_size(h, 7, 2, 3), out_size(w, 7, 2, 3)
    net.conv("conv1", 3, 64, 7, (h, w))
    h, w = out_size(h, 3, 2, 1), out_size(w, 3, 2, 1)
    net.work("maxpool", "pool", h * w * 64, 9)
    return h, w


def resnet18_backbone(net: Net, h: int, w: int) -> tuple[int, int, int]:
    """ResNet-18 without its classifier; returns (h, w, channels)."""
    h, w = _stem(net, h, w)
    cin = 64
    for stage, planes in enumerate((64, 128, 256, 512), start=1):
        for block in range(2):
            stride = 2 if stage > 1 and block == 0 else 1
            ho, wo = out_size(h, 3, stride, 1), out_size(w, 3, stride, 1)
            name = f"layer{stage}.{block}"
            net.conv(f"{name}.conv1", cin, planes, 3, (ho, wo))
            net.conv(f"{name}.conv2", planes, planes, 3, (ho, wo))
            if stride != 1 or cin != planes:
                net.conv(f"{name}.downsample", cin, planes, 1, (ho, wo))
            net.work(f"{name}.add", "add", ho * wo * planes, 2)
            h, w, cin = ho, wo, planes
    return h, w, cin


def ufld_resnet18(height: int = 288, width: int = 800, cells: int = 201, rows: int = 18,
                  lanes: int = 4) -> Net:
    """Ultra-Fast-Lane-Detection with a ResNet-18 backbone (ufld-model-py, ufld-demo-py)."""
    net = Net("WL-04 UFLD ResNet-18 288x800")
    h, w, c = resnet18_backbone(net, height, width)
    net.conv("pool", c, 8, 1, (h, w))
    net.fc("cls.fc1", 8 * h * w, 2048)
    net.fc("cls.fc2", 2048, cells * rows * lanes)
    net.work("argmax", "argmax", rows * lanes, cells)
    return net


def resnet50(size: int = 224) -> Net:
    """ResNet50-v1.5 with its 1000-class classifier."""
    net = Net("WL-10 ResNet50-v1.5 224")
    h, w = _stem(net, size, size)
    cin = 64
    for stage, (planes, blocks) in enumerate(((64, 3), (128, 4), (256, 6), (512, 3)), start=1):
        for block in range(blocks):
            stride = 2 if stage > 1 and block == 0 else 1
            ho, wo = out_size(h, 3, stride, 1), out_size(w, 3, stride, 1)
            name = f"layer{stage}.{block}"
            net.conv(f"{name}.conv1", cin, planes, 1, (h, w))
            net.conv(f"{name}.conv2", planes, planes, 3, (ho, wo))
            net.conv(f"{name}.conv3", planes, planes * 4, 1, (ho, wo))
            if block == 0:
                net.conv(f"{name}.downsample", cin, planes * 4, 1, (ho, wo))
            net.work(f"{name}.add", "add", ho * wo * planes * 4, 2)
            h, w, cin = ho, wo, planes * 4
    net.work("avgpool", "pool", cin, h * w)
    net.fc("fc", cin, 1000)
    net.work("argmax", "argmax", 1, 1000)
    return net


NETWORKS = (yolox_s, ufld_resnet18, resnet50)

#: Published MAC totals the layer tables must reproduce (within 2 %), in G MACs:
#: YOLOX-S 26.8 GFLOPs / 2 (yolox-readme, two operations per MAC by
#: yolox-model-utils); ResNet-50 4.089 G (torchvision-resnet metadata).
PUBLISHED_GMACS = {"WL-01 YOLOX-S 640": 13.4, "WL-10 ResNet50-v1.5 224": 4.089}


# --------------------------------------------------------------------------
# Mapping
# --------------------------------------------------------------------------


def layer_cycles(layer: Layer, rows: int, cols: int, depth: int) -> int:
    """Return the array cycles of one layer (see the module docstring)."""
    folds = math.ceil(layer.reduction / rows) * math.ceil(layer.cout / cols)
    cycles = 0
    left = layer.positions
    while left > 0:
        chunk = min(depth, left)
        left -= chunk
        cycles += folds * max(chunk, rows)
    return cycles + rows + cols


def map_net(net: Net, rows: int, cols: int, depth: int) -> dict[str, float]:
    """Return a network's MACs, array cycles and mapping utilisation on one shape."""
    macs = sum(layer.macs for layer in net.layers)
    cycles = sum(layer_cycles(layer, rows, cols, depth) for layer in net.layers)
    return {"macs": macs, "cycles": cycles, "utilisation": macs / (cycles * rows * cols)}


def map_layers(layers: Iterable[Layer], rows: int, cols: int, depth: int) -> dict[str, float]:
    """Return MACs, cycles and utilisation of a subset of layers."""
    chosen = list(layers)
    macs = sum(layer.macs for layer in chosen)
    cycles = sum(layer_cycles(layer, rows, cols, depth) for layer in chosen)
    return {"macs": macs, "cycles": cycles, "utilisation": macs / (cycles * rows * cols)}


def summary(nets: Sequence[Net]) -> dict[str, object]:
    """Return the whole analysis as a JSON-ready dictionary."""
    result: dict[str, object] = {"model": "weight-stationary, column fold outer", "depth": DEPTH}
    networks = {}
    for net in nets:
        convs = [layer for layer in net.layers if layer.positions > 1]
        fcs = [layer for layer in net.layers if layer.positions == 1]
        vec = {}
        for item in net.vec:
            entry = vec.setdefault(item.kind, {"elements": 0, "inputs": 0})
            entry["elements"] += item.elements
            entry["inputs"] += item.elements * item.window
        networks[net.name] = {
            "gmacs": round(sum(layer.macs for layer in net.layers) / 1e9, 4),
            "conv_gmacs": round(sum(layer.macs for layer in convs) / 1e9, 4),
            "fc_gmacs": round(sum(layer.macs for layer in fcs) / 1e9, 6),
            "weights_mb": round(sum(layer.weight_bytes for layer in net.layers) / 1e6, 3),
            "max_conv_reduction": max(layer.reduction for layer in convs),
            "max_fc_reduction": max((layer.reduction for layer in fcs), default=0),
            "max_column_fold_weights_kib": max(
                layer.reduction * min(layer.cout, 64) for layer in net.layers
            )
            / 1024,
            "vector_work": vec,
            "shapes": {
                f"{r}x{c}": {
                    "network": _round(map_net(net, r, c, DEPTH)),
                    "convolutions": _round(map_layers(convs, r, c, DEPTH)),
                }
                for r, c in SHAPES
            },
            "depths_64x64": {
                str(d): _round(map_layers(convs, 64, 64, d)) for d in DEPTHS
            },
        }
    result["networks"] = networks
    return result


def _round(values: dict[str, float]) -> dict[str, float]:
    """Round the utilisation for the report."""
    return {k: (round(v, 4) if k == "utilisation" else v) for k, v in values.items()}


def check(nets: Sequence[Net]) -> list[str]:
    """Compare the layer tables with the published MAC totals."""
    problems = []
    for net in nets:
        published = PUBLISHED_GMACS.get(net.name)
        if published is None:
            continue
        got = sum(layer.macs for layer in net.layers) / 1e9
        if abs(got / published - 1) > 0.02:
            problems.append(f"{net.name}: {got:.3f} G MACs against {published} published")
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    """Write the mapping report; exit 1 when a MAC total misses its published figure."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="perf/mapping/ws-mapping.json")
    args = parser.parse_args(argv)
    nets = [build() for build in NETWORKS]
    problems = check(nets)
    for problem in problems:
        print(f"error: {problem}")
    report = summary(nets)
    Path(args.out).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
