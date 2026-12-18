// SPDX-License-Identifier: Apache-2.0
// sim1_aes_sbox_formal: formal harness of the pilot AES core's combinational blocks,
// sim1_aes_sbox and sim1_aes_mixcol (BLK-pilot-aes, VP-043). The RTL is instantiated unchanged
// and compared, for every input, with the definitions of FIPS 197: the S-box is the affine
// map of the inverse in GF(2^8) (section 5.1.1), MixColumns the product with the matrix
// {02 03 01 01} (section 5.1.3). The references below use the bit-serial GF(2^8) multiplier
// f_gf_mul, a different construction from the RTL's gate network and its xtime form.
`default_nettype none

module sim1_aes_sbox_formal (
    input wire [ 7:0] a,   // S-box input, any byte
    input wire [31:0] col  // MixColumns input, any column
);

  // ---------------------------------------------------------------- devices under test
  wire [ 7:0] y;
  wire [31:0] mix;

  sim1_aes_sbox dut_sbox (
      .a(a),
      .y(y)
  );

  sim1_aes_mixcol dut_mixcol (
      .col(col),
      .mix(mix)
  );

  // ---------------------------------------------------------------- reference: GF(2^8)
  // The inverse of a is the byte whose product with a is 1 (0 for a = 0): the solver picks
  // it, and the assumption pins it down, because the inverse is unique.
  (* anyseq *) wire [7:0] f_inv;
  wire [7:0] f_one;
  f_gf_mul f_inverse (
      .u(a),
      .v(f_inv),
      .p(f_one)
  );
  always @(*) begin
    if (a == 8'h00) assume (f_inv == 8'h00);
    else assume (f_one == 8'h01);
  end

  // Affine map of FIPS 197: b_i ^ b_(i+4) ^ b_(i+5) ^ b_(i+6) ^ b_(i+7) ^ c_i, c = 0x63.
  // Bit i takes bit i + n of the inverse: a rotation to the right by n, to the left by 8 - n.
  wire [7:0] f_sbox = f_inv ^ {f_inv[3:0], f_inv[7:4]} ^ {f_inv[4:0], f_inv[7:5]} ^
      {f_inv[5:0], f_inv[7:6]} ^ {f_inv[6:0], f_inv[7]} ^ 8'h63;

  // MixColumns: row r of the result is 2 * c[r] ^ 3 * c[r+1] ^ c[r+2] ^ c[r+3].
  wire [31:0] f_mix;
  genvar r;
  generate
    for (r = 0; r < 4; r = r + 1) begin : g_row
      wire [7:0] f_c0 = col[8*r+:8];
      wire [7:0] f_c1 = col[8*((r+1)%4)+:8];
      wire [7:0] f_c2 = col[8*((r+2)%4)+:8];
      wire [7:0] f_c3 = col[8*((r+3)%4)+:8];
      wire [7:0] f_two;
      wire [7:0] f_three;
      f_gf_mul f_by2 (
          .u(f_c0),
          .v(8'h02),
          .p(f_two)
      );
      f_gf_mul f_by3 (
          .u(f_c1),
          .v(8'h03),
          .p(f_three)
      );
      assign f_mix[8*r+:8] = f_two ^ f_three ^ f_c2 ^ f_c3;
    end
  endgenerate

  // ---------------------------------------------------------------- properties
  always @(*) begin
    assert (y == f_sbox);
    assert (mix == f_mix);
  end

  // ---------------------------------------------------------------- covers
  // Known values of FIPS 197 are reachable under the assumption (the proof is not vacuous).
  always @(*) begin
    cover (a == 8'h00 && y == 8'h63);
    cover (a == 8'h53 && y == 8'hed);
    cover (a == 8'hff && y == 8'h16);
    cover (col == 32'h305dbfd4 && mix == 32'he5816604);
  end

endmodule

// f_gf_mul: reference product in GF(2^8) modulo x^8 + x^4 + x^3 + x + 1, one bit of v per
// stage (shift-and-add).
module f_gf_mul (
    input  wire [7:0] u,
    input  wire [7:0] v,
    output wire [7:0] p
);

  wire [7:0] f_shift[0:8];
  wire [7:0] f_sum  [0:8];
  assign f_shift[0] = u;
  assign f_sum[0]   = 8'h00;

  genvar i;
  generate
    for (i = 0; i < 8; i = i + 1) begin : g_bit
      assign f_sum[i+1]   = f_sum[i] ^ (v[i] ? f_shift[i] : 8'h00);
      assign f_shift[i+1] = {f_shift[i][6:0], 1'b0} ^ (f_shift[i][7] ? 8'h1b : 8'h00);
    end
  endgenerate

  assign p = f_sum[8];

endmodule

`default_nettype wire
