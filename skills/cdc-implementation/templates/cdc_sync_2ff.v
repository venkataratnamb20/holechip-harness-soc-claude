// SPDX-License-Identifier: Apache-2.0
// cdc_sync_2ff: flop synchronizer for one single-bit level (S5 CDC Synchronizer `2-flop`).
// Template of the soc plugin's cdc-implementation skill. Use it for a level that may change
// at any time (a status bit, an enable, a pin); never for a bus (bits arrive in different
// cycles), and never for a pulse shorter than two destination cycles (use cdc_pulse_sync).
// Keep the instance name u_sync_<signal> so cdc-review.md can name it.
`default_nettype none

module cdc_sync_2ff #(
    parameter integer STAGES      = 2,    // 2 minimum; 3 when the destination clock is fast
    parameter [0:0]   RESET_VALUE = 1'b0  // the level the destination sees during reset
) (
    input  wire clk_dst,
    input  wire rst_dst_n,
    input  wire d_async,  // driven by another clock domain or a pin, from a flop (no logic)
    output wire q
);

  reg [STAGES-1:0] sync_q;  // sync_q[0] may go metastable; nothing but sync_q[1] reads it

  always @(posedge clk_dst or negedge rst_dst_n) begin
    if (!rst_dst_n) sync_q <= {STAGES{RESET_VALUE}};
    else sync_q <= {sync_q[STAGES-2:0], d_async};
  end

  assign q = sync_q[STAGES-1];

endmodule

`default_nettype wire
