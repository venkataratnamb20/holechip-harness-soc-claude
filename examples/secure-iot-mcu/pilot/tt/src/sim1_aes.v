// SPDX-License-Identifier: Apache-2.0
// sim1_aes: 8-bit serial AES-128 encryption (BLK-pilot-aes, sub-block aes8, REQ-PERF-008).
//
// Ports are those of microarch-spec.md: data_i and data_o are byte streams with valid/ready.
// BLK-pilot-hostif sends each command as a frame on data_i, the opcode of isa.md first:
//
//   0x62 PILOT.AES   16 key bytes, 16 block bytes: encrypt the block and send the 16
//                    ciphertext bytes on data_o (FIPS 197 byte order).
//   0x63 PILOT.TEST  select (ignored here): send the 16 state bytes on data_o, unchanged.
//                    The state is readable only after a finished encryption, when it is the
//                    ciphertext: after reset or an abandoned command the bytes read as zero,
//                    so the read-out never shows a state that still depends on the key alone.
//
// The state and the key are four rows of four bytes each; a row is a byte-wide shift register
// whose head is column 0. One S-box serves the state and the key schedule. A round takes 24
// cycles:
//   A_SUB  16 cycles  each row turns four times through the S-box (SubBytes); row r also turns
//                     r times plainly while row 0 is at the S-box (ShiftRows);
//   A_KEY   4 cycles  column 0 of the next round key: k[r][0] ^= S-box(k[r+1][3]) ^ rcon;
//   A_MIX   4 cycles  every row turns once per cycle: the state takes MixColumns of the column
//                     at the heads, XOR the next round-key column (AddRoundKey); the key rows
//                     take k[r][c] ^ k[r][c-1], the rest of the next round key.
// The first AddRoundKey happens while the block is loaded: each block byte is XORed with the
// key byte at the head of its key row, which turns with it. Round 10 has no MixColumns.
// The key register ends holding the last round key, never the key itself; the state and the
// key are data and have no reset. data_i_ready is low from the last byte of a frame until the
// command has finished and its bytes are taken.
`default_nettype none

module sim1_aes (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] data_i,        // command frames: key and plaintext bytes
    input  wire       data_i_valid,
    output wire       data_i_ready,
    output wire [7:0] data_o,        // ciphertext bytes; state bytes in a test read-out
    output wire       data_o_valid,
    input  wire       data_o_ready
);

  localparam [7:0] OP_AES = 8'h62;
  localparam [7:0] OP_TEST = 8'h63;

  localparam [2:0] A_IDLE = 3'd0;  // wait for an opcode
  localparam [2:0] A_TSEL = 3'd1;  // PILOT.TEST: the select byte
  localparam [2:0] A_LOAD = 3'd2;  // 16 key bytes, then 16 block bytes
  localparam [2:0] A_SUB = 3'd3;
  localparam [2:0] A_KEY = 3'd4;
  localparam [2:0] A_MIX = 3'd5;
  localparam [2:0] A_OUT = 3'd6;   // 16 state bytes on data_o

  reg  [ 2:0] state;
  reg  [ 4:0] j;     // byte or cycle of the state
  reg  [ 3:0] rnd;   // round, 1 to 10
  reg  [ 7:0] rcon;  // round constant of the next key expansion
  reg         st_ok;  // the state is the ciphertext of a finished encryption

  wire        take = data_i_valid & data_i_ready;
  wire        give = data_o_valid & data_o_ready;

  wire [31:0] st_head;  // column at the heads of the state rows, row r in byte r
  wire [31:0] k_tail;   // column at the tails of the key rows
  wire [31:0] mix;
  wire [ 7:0] sbox_a;
  wire [ 7:0] sbox_y;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state <= A_IDLE;
      j     <= 5'd0;
      rnd   <= 4'd0;
      rcon  <= 8'h01;
      st_ok <= 1'b0;
    end else begin
      case (state)
        A_IDLE: begin
          j <= 5'd0;
          if (take) begin
            if (data_i == OP_AES) begin
              st_ok <= 1'b0;
              state <= A_LOAD;
            end else if (data_i == OP_TEST) state <= A_TSEL;
          end
        end
        A_TSEL: begin
          if (take) state <= A_OUT;
        end
        A_LOAD: begin
          if (take) begin
            j <= j + 5'd1;
            if (j == 5'd31) begin
              j     <= 5'd0;
              rnd   <= 4'd1;
              rcon  <= 8'h01;
              state <= A_SUB;
            end
          end
        end
        A_SUB: begin
          j <= j + 5'd1;
          if (j == 5'd15) begin
            j     <= 5'd0;
            state <= A_KEY;
          end
        end
        A_KEY: begin
          j <= j + 5'd1;
          if (j == 5'd3) begin
            j     <= 5'd0;
            rcon  <= {rcon[6:0], 1'b0} ^ (rcon[7] ? 8'h1b : 8'h00);
            state <= A_MIX;
          end
        end
        A_MIX: begin
          j <= j + 5'd1;
          if (j == 5'd3) begin
            j <= 5'd0;
            if (rnd == 4'd10) begin
              st_ok <= 1'b1;
              state <= A_OUT;
            end else begin
              rnd   <= rnd + 4'd1;
              state <= A_SUB;
            end
          end
        end
        A_OUT: begin
          if (give) begin
            j <= j + 5'd1;
            if (j == 5'd15) state <= A_IDLE;
          end
        end
        default: state <= A_IDLE;
      endcase
    end
  end

  assign data_i_ready = (state == A_IDLE) || (state == A_TSEL) || (state == A_LOAD);
  assign data_o_valid = (state == A_OUT);
  assign data_o = st_ok ? st_head[8*j[1:0]+:8] : 8'h00;

  // One S-box: the state row at the S-box in A_SUB, the key column 3 in A_KEY.
  wire [1:0] k_row = j[1:0] + 2'd1;  // row r takes the S-box of row r + 1 (RotWord)
  assign sbox_a = (state == A_KEY) ? k_tail[8*k_row+:8] : st_head[8*j[3:2]+:8];

  sim1_aes_sbox u_sbox (
      .a(sbox_a),
      .y(sbox_y)
  );

  sim1_aes_mixcol u_mixcol (
      .col(st_head),
      .mix(mix)
  );

  wire mix_col = (state == A_MIX) && (rnd != 4'd10);  // round 10: AddRoundKey only
  wire key_chain = (state == A_MIX) && (j[1:0] != 2'd0);  // k[r][c] ^= k[r][c-1] for c > 0

  genvar r;
  generate
    for (r = 0; r < 4; r = r + 1) begin : g_row
      reg  [31:0] st;  // state row r: column c in byte c, the head is column 0
      reg  [31:0] k;   // key row r

      wire [ 7:0] k_in = k[7:0] ^ (key_chain ? k[31:24] : 8'h00);
      wire        mine = (j[1:0] == r);

      // State row: load, SubBytes with ShiftRows, MixColumns with AddRoundKey, read-out.
      wire        st_sub = (state == A_SUB) && (j[3:2] == r);
      wire        st_rot;  // ShiftRows: row r turns r times while row 0 is at the S-box
      wire        st_ld = (state == A_LOAD) && take && j[4] && mine;
      wire        st_rd = (state == A_OUT) && give && mine;
      wire        st_en = st_ld || st_sub || st_rot || (state == A_MIX) || st_rd;
      wire [ 7:0] st_x = st_ld ? data_i : (st_sub ? sbox_y : (mix_col ? mix[8*r+:8] : st[7:0]));
      wire [ 7:0] st_in = st_x ^ ((st_ld || (state == A_MIX)) ? k_in : 8'h00);  // AddRoundKey

      // Key row: load, column 0 of the next round key in place, then the other columns.
      wire        k_ld = (state == A_LOAD) && take && !j[4] && mine;
      wire        k_sub = (state == A_KEY) && mine;
      wire [ 7:0] k_rcon = (r == 0) ? rcon : 8'h00;

      always @(posedge clk) begin
        if (st_en) st <= {st_in, st[31:8]};
        if (k_ld) k <= {data_i, k[31:8]};
        else if (st_ld || (state == A_MIX)) k <= {k_in, k[31:8]};
        else if (k_sub) k[7:0] <= k[7:0] ^ sbox_y ^ k_rcon;
      end

      if (r == 0) begin : g_row0
        assign st_rot = 1'b0;
      end else begin : g_rows
        assign st_rot = (state == A_SUB) && (j[3:2] == 2'd0) && (j[1:0] < r);
      end

      assign st_head[8*r+:8] = st[7:0];
      assign k_tail[8*r+:8]  = k[31:24];
    end
  endgenerate

endmodule

`default_nettype wire
