// SPDX-License-Identifier: Apache-2.0
// sim1_aes_mixcol: MixColumns of FIPS 197 on one column (BLK-pilot-aes, sub-block aes8).
// Each output byte is 2*a ^ 3*b ^ c ^ d over GF(2^8) with the AES polynomial x^8 + x^4 + x^3 +
// x + 1, written as a ^ t ^ xtime(a ^ b) with t the XOR of the four bytes.
`default_nettype none

module sim1_aes_mixcol (
    input  wire [31:0] col,  // rows 0 to 3 of the column in bytes 0 to 3
    output wire [31:0] mix
);

  wire [7:0] a0 = col[7:0];
  wire [7:0] a1 = col[15:8];
  wire [7:0] a2 = col[23:16];
  wire [7:0] a3 = col[31:24];
  wire [7:0] t = a0 ^ a1 ^ a2 ^ a3;

  // Multiply by x: shift left and reduce by 0x1b when bit 7 was set.
  function [7:0] xtime;
    input [7:0] v;
    begin
      xtime = {v[6:0], 1'b0} ^ (v[7] ? 8'h1b : 8'h00);
    end
  endfunction

  assign mix[7:0]   = a0 ^ t ^ xtime(a0 ^ a1);
  assign mix[15:8]  = a1 ^ t ^ xtime(a1 ^ a2);
  assign mix[23:16] = a2 ^ t ^ xtime(a2 ^ a3);
  assign mix[31:24] = a3 ^ t ^ xtime(a3 ^ a0);

endmodule

`default_nettype wire
