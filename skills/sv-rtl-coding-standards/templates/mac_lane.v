// SPDX-License-Identifier: Apache-2.0
// mac_lane: one INT8 x INT8 multiply-accumulate lane (example block BLK-mac-array).
// Template of the npu plugin's sv-rtl-coding-standards skill: copy it to
// rtl/<block>/<prefix>_mac_lane.v (or pilot/tt/src/ for a Tiny Tapeout tile), rename the
// module to match the file, and keep the style: one module per file, `default_nettype none,
// asynchronous active-low reset on every state flop, registered outputs, no latches.
`default_nettype none

module mac_lane #(
    parameter integer ACC_W = 32  // accumulator width; a dot product of up to 2^(ACC_W-16) terms
) (
    input  wire                    clk,
    input  wire                    rst_n,      // asserted asynchronously, released synchronously upstream
    input  wire                    in_valid,   // a and b carry one term this cycle
    input  wire                    in_last,    // the term ends the dot product
    input  wire signed [      7:0] a,
    input  wire signed [      7:0] b,
    output reg  signed [ACC_W-1:0] acc,        // the dot product while out_valid is high
    output reg                     out_valid   // one-cycle pulse after the last term
);

  // Sign-extend before multiplying so every operand has the width of the result.
  wire signed [     15:0] a_ext = {{8{a[7]}}, a};
  wire signed [     15:0] b_ext = {{8{b[7]}}, b};
  wire signed [     15:0] product = a_ext * b_ext;  // fits: |a * b| <= 2^14
  wire signed [ACC_W-1:0] term = {{(ACC_W - 16) {product[15]}}, product};

  reg first;  // the next term starts a new dot product

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      acc       <= {ACC_W{1'b0}};
      out_valid <= 1'b0;
      first     <= 1'b1;
    end else begin
      out_valid <= in_valid & in_last;
      if (in_valid) begin
        acc   <= first ? term : acc + term;
        first <= in_last;
      end
    end
  end

endmodule

`default_nettype wire
