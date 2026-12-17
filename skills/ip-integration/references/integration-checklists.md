# Integration checklists

Walk the list for every IP and every bus port before the IP's row goes into the IP table. A failed item is fixed or becomes a waiver with a reason. The protocol rules below paraphrase the specifications cited under each heading; read the specification for anything not listed.

## Every IP

- [ ] Commit hash pinned; the files copied at that commit with their LICENSE and NOTICE.
- [ ] SPDX licence read from the LICENSE file; a licence outside the contract's list has an `ip` waiver.
- [ ] Modules renamed or prefixed where a name could clash; one module per file.
- [ ] Files added to `eda/config.toml` `sources` in compile order; include folders and defines set.
- [ ] Clock and reset mapped to S5 clocks and to a reset synchronizer in each domain.
- [ ] Parameters set for the project (widths, depths); no default left by accident.
- [ ] Unused inputs tied to constants; unused outputs collected in an `_unused` wire.
- [ ] No `initial` block or simulation-only construct reaches synthesis (check `ifdef` guards).
- [ ] Lint run on the target; vendor warnings waived with the IP's ID, not edited.
- [ ] Synthesis run: no latch, no unexpected blackbox, area within the block budget.
- [ ] DFT: the scan-ready rules of `npu-eda dftcheck` hold inside the IP, or the findings are waived.
- [ ] A bench exercises the IP through the project's own ports.

## AXI4-Lite

AMBA AXI and ACE Protocol Specification, handshake and AXI4-Lite chapters: https://developer.arm.com/documentation/ihi0022/latest/

- [ ] Five independent channels (AW, W, B, AR, R); the subordinate accepts AW and W in either order.
- [ ] A source never waits for READY before asserting VALID; once VALID is high it stays high until the handshake.
- [ ] While VALID is high and READY low, the payload does not change.
- [ ] No combinational path from an input to an output of the interface.
- [ ] Every VALID is low during reset and in the first cycle after it.
- [ ] Every write gets one B response and every read one R beat; BRESP and RRESP use OKAY or SLVERR as the register map says.
- [ ] Data width 32 or 64 bits; WSTRB honoured byte by byte (or the register map says writes are full width only).
- [ ] Unmapped addresses answer with an error response, never a hang.

## APB

AMBA APB Protocol Specification: https://developer.arm.com/documentation/ihi0024/latest/

- [ ] Setup phase (PSEL high, PENABLE low) for exactly one cycle, then the access phase (PENABLE high).
- [ ] PADDR, PWRITE, PWDATA (and PSTRB, PPROT in APB4) stable from setup to the end of the access phase.
- [ ] PREADY extends the access phase; a subordinate without wait states ties it high.
- [ ] PSLVERR is valid only in the last cycle of the access phase; it answers unmapped or illegal accesses.
- [ ] Read data PRDATA is valid in the last cycle of the access phase; registers follow their Access policy (`RW1C`, `RO`).
- [ ] The register block from `regmap.py --emit-sv` is the subordinate; the address decoder selects one PSEL per block.

## SPI

No single standard defines SPI; the clock modes and framing below are the de facto convention (for example Analog Devices, "Introduction to SPI Interface": https://www.analog.com/en/resources/analog-dialogue/articles/introduction-to-spi-interface.html).

- [ ] Mode fixed and documented: CPOL and CPHA (mode 0 samples on the rising edge of SCK and shifts on the falling edge).
- [ ] Bit order (MSB first is usual) and frame length stated in the Port table's description.
- [ ] Chip select frames every transfer; the bit counter resets when CS goes inactive.
- [ ] SCK handled one of two ways: oversampled by the core clock (at least four core clocks per SCK period, SCK and CS through 2-flop synchronizers, edges detected in the core domain: no second clock domain), or used as its own clock with the CDC rows of `clock-reset.md` and their synchronizers.
- [ ] MISO driven only while CS is active (on a Tiny Tapeout tile: a `uio` pin whose `uio_oe` bit follows CS).
- [ ] Back-to-back frames and a CS released mid-byte are tested.

## Wishbone

Wishbone B4 specification: https://cdn.opencores.org/downloads/wbspec_b4.pdf

- [ ] Classic or pipelined mode chosen and the same on both sides (pipelined adds STALL).
- [ ] A cycle is CYC high; a transfer is STB high; the subordinate ends it with exactly one of ACK, ERR or RTY.
- [ ] ACK never asserted without STB; in classic mode, the manager holds address and data until ACK.
- [ ] SEL selects bytes; a subordinate that ignores SEL says so in the register map.
- [ ] RST_I is synchronous in the specification; map it to the project's reset style through the reset synchronizer.
