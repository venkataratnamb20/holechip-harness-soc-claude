// SPDX-License-Identifier: Apache-2.0
// cdc_pulse_sync: toggle synchronizer for single-cycle events (S5 CDC Synchronizer `pulse`).
// Template of the soc plugin's cdc-implementation skill. Each source pulse flips a toggle
// flop; the destination synchronizes the toggle and turns each change back into one pulse.
// Source pulses must be at least three destination cycles apart (two synchronizer stages and
// the edge detector); closer events need cdc_handshake or cdc_async_fifo.
`default_nettype none

module cdc_pulse_sync (
    input  wire clk_src,
    input  wire rst_src_n,
    input  wire pulse_src,  // one source cycle per event
    input  wire clk_dst,
    input  wire rst_dst_n,
    output wire pulse_dst   // one destination cycle per event
);

  reg toggle_src;

  always @(posedge clk_src or negedge rst_src_n) begin
    if (!rst_src_n) toggle_src <= 1'b0;
    else if (pulse_src) toggle_src <= ~toggle_src;
  end

  reg [2:0] sync_dst;  // [1:0] synchronize, [2] remembers the last level for the edge

  always @(posedge clk_dst or negedge rst_dst_n) begin
    if (!rst_dst_n) sync_dst <= 3'b000;
    else sync_dst <= {sync_dst[1:0], toggle_src};
  end

  assign pulse_dst = sync_dst[2] ^ sync_dst[1];

endmodule

`default_nettype wire
