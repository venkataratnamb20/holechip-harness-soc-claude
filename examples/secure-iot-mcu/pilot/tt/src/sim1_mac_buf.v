// SPDX-License-Identifier: Apache-2.0
// sim1_mac_buf: the 32-byte flip-flop buffer of the pilot MAC slice (BLK-pilot-mac, sub-block
// buf, REQ-MEM-006). A byte-wide shift register: a byte enters at the tail and the oldest byte
// leaves at the head. The two head bytes are one weight and activation pair of a MAC step.
// The bytes are data, not state: they have no reset and are defined by PILOT.LOADW, which
// always shifts 32 bytes (the host's bytes, then zeros).
`default_nettype none

module sim1_mac_buf (
    input  wire       clk,
    input  wire       shift,  // move every byte one place towards the head
    input  wire [7:0] din,    // byte entering at the tail
    output wire [7:0] head,   // oldest byte
    output wire [7:0] next    // the byte behind it
);

  reg [255:0] mem;  // byte i in mem[8*i +: 8]; byte 0 is the head

  always @(posedge clk) begin
    if (shift) mem <= {din, mem[255:8]};
  end

  assign head = mem[7:0];
  assign next = mem[15:8];

endmodule

`default_nettype wire
