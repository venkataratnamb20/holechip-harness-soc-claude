// SPDX-License-Identifier: Apache-2.0
// cdc_reset_sync: reset synchronizer, asserted asynchronously and released synchronously
// (S5 Reset table kind `async-assert-sync-deassert`). Template of the soc plugin's
// cdc-implementation skill: one instance per clock domain, in that domain's clock.
// test_mode bypasses the synchronizer so the reset pin controls every flop during scan test
// (the dftcheck rule on uncontrollable asynchronous resets); tie it to 1'b0 when the design
// has no test mode.
`default_nettype none

module cdc_reset_sync #(
    parameter integer STAGES = 2
) (
    input  wire clk,
    input  wire rst_async_n,  // the reset pin or the parent domain's reset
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
