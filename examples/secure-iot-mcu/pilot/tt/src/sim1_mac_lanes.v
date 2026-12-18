// SPDX-License-Identifier: Apache-2.0
// sim1_mac_lanes: the four INT8 MAC lanes of the pilot (BLK-pilot-mac, sub-block lanes,
// REQ-PERF-007, REQ-NUM-001). Each lane is an INT32 accumulator; the lanes take turns on one
// signed 8 x 8 multiplier and one 32-bit adder, one lane per clock cycle (microarch-spec.md,
// section 5). The accumulators form a ring: the lane at the head is updated and the ring turns
// by one lane, so after four steps every lane is back in its place. The accumulators need no
// reset: sim1_mac clears the ring after reset and after every requantised step.
`default_nettype none

module sim1_mac_lanes (
    input  wire              clk,
    input  wire              step,  // turn the ring by one lane, updating the head lane
    input  wire              clr,   // 1: the head lane becomes zero; 0: head + a * b
    input  wire signed [7:0] a,     // weight
    input  wire signed [7:0] b,     // activation
    output wire       [31:0] head   // accumulator of the lane at the head
);

  reg [127:0] ring;  // lane at the head in ring[31:0]

  // Sign-extend before multiplying so every operand has the width of the result.
  wire signed [15:0] a_ext = {{8{a[7]}}, a};
  wire signed [15:0] b_ext = {{8{b[7]}}, b};
  wire signed [15:0] product = a_ext * b_ext;  // fits: |a * b| <= 2^14
  wire        [31:0] sum = ring[31:0] + {{16{product[15]}}, product};

  always @(posedge clk) begin
    if (step) ring <= {clr ? 32'd0 : sum, ring[127:32]};
  end

  assign head = ring[31:0];

endmodule

`default_nettype wire
