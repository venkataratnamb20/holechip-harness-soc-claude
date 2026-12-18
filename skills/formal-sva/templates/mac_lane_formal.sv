// SPDX-License-Identifier: Apache-2.0
// mac_lane_formal: formal harness of mac_lane (template of the soc plugin's formal-sva skill).
// It instantiates the RTL unchanged and checks it from the outside. Open-source Yosys reads
// immediate assertions, assumptions and covers in clocked blocks, with $past, $stable, $rose
// and $fell; it has no `bind`, no concurrent `assert property (@(posedge clk) a |-> b)` (those
// need the Verific front end) and no hierarchical references into the DUT.
`default_nettype none

module mac_lane_formal (
    input wire       clk,
    input wire       rst_n,
    input wire       in_valid,
    input wire       in_last,
    input wire [7:0] a,
    input wire [7:0] b
);
  localparam integer ACC_W = 20;  // narrower than the RTL default: same logic, faster proofs

  wire signed [ACC_W-1:0] acc;
  wire                    out_valid;

  mac_lane #(
      .ACC_W(ACC_W)
  ) dut (
      .clk      (clk),
      .rst_n    (rst_n),
      .in_valid (in_valid),
      .in_last  (in_last),
      .a        (a),
      .b        (b),
      .acc      (acc),
      .out_valid(out_valid)
  );

  // ---------------------------------------------------------------- environment
  reg f_past_valid = 1'b0;
  always @(posedge clk) f_past_valid <= 1'b1;

  initial assume (!rst_n);  // start in reset

  // ---------------------------------------------------------------- reference model
  // The dot product built from the inputs alone, independently of the RTL's registers.
  wire signed [ACC_W-1:0] f_term = $signed(a) * $signed(b);
  reg signed  [ACC_W-1:0] f_sum;
  reg                     f_first;
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      f_sum   <= 0;
      f_first <= 1'b1;
    end else if (in_valid) begin
      f_sum   <= f_first ? f_term : f_sum + f_term;
      f_first <= in_last;
    end
  end

  // ---------------------------------------------------------------- properties
  always @(posedge clk) begin
    if (f_past_valid && $past(rst_n) && rst_n) begin
      // out_valid pulses exactly one cycle after a last term.
      assert (out_valid == $past(in_valid && in_last));
      // The result equals the reference dot product.
      if (out_valid) assert (acc == f_sum);
    end
    if (!rst_n) assert (!out_valid);
  end

  // ---------------------------------------------------------------- covers
  reg [1:0] f_terms = 2'd0;  // terms of the current dot product, saturating at 3
  always @(posedge clk) begin
    if (!rst_n) f_terms <= 2'd0;
    else if (in_valid) f_terms <= in_last ? 2'd0 : (f_terms == 2'd3 ? 2'd3 : f_terms + 2'd1);
  end
  always @(posedge clk) begin
    if (rst_n) cover (in_valid && in_last && f_terms == 2'd2);  // a three-term dot product
    if (rst_n) cover (out_valid && acc < 0);  // a negative result
  end

endmodule

`default_nettype wire
