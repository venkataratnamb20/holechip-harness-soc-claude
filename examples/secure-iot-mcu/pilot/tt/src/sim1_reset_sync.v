// SPDX-License-Identifier: Apache-2.0
// sim1_reset_sync: reset synchronizer of the pilot tile (BLK-pilot-hostif), from the npu
// plugin's cdc-implementation library (cdc_reset_sync). rst_pilot_n of clock-reset.md:
// asserted asynchronously by the Tiny Tapeout rst_n pin, released synchronously to clk_pilot.
// test_mode bypasses the synchronizer so the reset pin controls every flop during scan test.
`default_nettype none

module sim1_reset_sync #(
    parameter integer STAGES = 2
) (
    input  wire clk,
    input  wire rst_async_n,  // the rst_n pin
    input  wire test_mode,    // 1: the pin drives the reset directly (scan test only)
    output wire rst_sync_n    // reset of every flop clocked by clk
);

  reg [STAGES-1:0] sync_q;

  always @(posedge clk or negedge rst_async_n) begin
    if (!rst_async_n) sync_q <= {STAGES{1'b0}};
    else sync_q <= {sync_q[STAGES-2:0], 1'b1};
  end

  assign rst_sync_n = test_mode ? rst_async_n : sync_q[STAGES-1];

endmodule

`default_nettype wire
