// SPDX-License-Identifier: Apache-2.0
// sim1_mac_rq: requantisation and ReLU of the pilot MAC slice (BLK-pilot-mac, sub-block rq,
// REQ-NUM-001). It rescales an INT32 accumulator to INT8 exactly as the golden model's
// npu_golden.quant.requantize does (TensorFlow Lite Micro's default double rounding):
//
//   high   = floor((acc * m + 2^30) / 2^31)       SaturatingRoundingDoublingHighMul, m < 2^31
//   scaled = RoundingDivideByPOT(high, s - 31)    ties away from zero
//   result = min(max(scaled, 0), 127)             ReLU, then saturation
//
// The 32 x 31-bit multiply is a shift-and-add loop of 31 cycles on one 33-bit adder: bit i of
// the product leaves at step i, so the last bit shifted out is bit 30 of the product, the
// rounding bit of the high multiply. The right shift is one bit per cycle through the same
// adder, keeping the last bit shifted out (round) and the OR of the earlier ones (sticky): a
// positive value rounds up on round, a negative one on round and sticky. The multiplier m and
// the shift s are the per-channel constants of the step, loaded by sim1_mac; they are data
// and have no reset. m turns by one byte after every eight steps, so the loop reads its bits
// from the low byte and m is whole again when the multiply ends.
`default_nettype none

module sim1_mac_rq (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        ld_m,    // shift one multiplier byte in, least significant byte first
    input  wire        ld_s,    // load the right shift s (31 to 62)
    input  wire [ 7:0] din,     // the byte for ld_m or ld_s
    input  wire        start,   // requantise acc: one-cycle pulse
    input  wire [31:0] acc,     // INT32 accumulator, stable from start until done
    output wire        done,    // result holds the output of the last start
    output wire [ 7:0] result   // INT8 output after ReLU, 0 to 127
);

  localparam [2:0] R_IDLE = 3'd0;
  localparam [2:0] R_MUL = 3'd1;   // 31 shift-and-add steps
  localparam [2:0] R_RND1 = 3'd2;  // add the rounding bit of the high multiply
  localparam [2:0] R_SHR = 3'd3;   // s - 31 one-bit right shifts
  localparam [2:0] R_RND2 = 3'd4;  // round the shifted value
  localparam [2:0] R_DONE = 3'd5;

  reg [ 2:0] state;
  reg [ 4:0] cnt;     // multiplier bit in R_MUL, shifts left in R_SHR
  reg [31:0] m;       // multiplier mantissa, 2^30 to 2^31 - 1 (bit 31 is not used)
  wire       m_turn = (state == R_MUL) && ((cnt[2:0] == 3'd7) || (cnt == 5'd30));
  reg [ 4:0] e;       // s - 31
  reg [31:0] hi;      // running high part of the product, then the shifted value
  reg        rbit;    // last bit shifted out
  reg        sticky;  // OR of the bits shifted out before it

  wire        m_bit = m[{2'b00, cnt[2:0]}];
  wire        round_up = rbit & (~hi[31] | sticky);
  wire        first = (state == R_MUL) && (cnt == 5'd0);  // the product starts at zero
  wire [32:0] add_a = first ? 33'd0 : {hi[31], hi};
  wire [32:0] add_b = ((state == R_MUL) && m_bit) ? {acc[31], acc} : 33'd0;
  wire        add_c = (state == R_RND1) ? rbit : ((state == R_RND2) ? round_up : 1'b0);
  // One adder with a carry-in: the appended bits add 1 + add_c below the binary point.
  wire [33:0] add_x = {add_a, 1'b1} + {add_b, add_c};
  wire [32:0] t = add_x[33:1];

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state <= R_IDLE;
      cnt   <= 5'd0;
    end else if (start) begin
      state <= R_MUL;
      cnt   <= 5'd0;
    end else begin
      case (state)
        R_MUL: begin
          cnt <= cnt + 5'd1;
          if (cnt == 5'd30) state <= R_RND1;
        end
        R_RND1: begin
          cnt   <= e;
          state <= (e == 5'd0) ? R_DONE : R_SHR;
        end
        R_SHR: begin
          cnt <= cnt - 5'd1;
          if (cnt == 5'd1) state <= R_RND2;
        end
        R_RND2:  state <= R_DONE;
        default: state <= state;
      endcase
    end
  end

  // Data registers: written before they are read, so they need no reset.
  always @(posedge clk) begin
    if (ld_m || m_turn) m <= {ld_m ? din : m[7:0], m[31:8]};
    if (ld_s) e <= din[4:0] - 5'd31;  // (s - 31) modulo 32 for s from 31 to 62
    case (state)
      R_MUL, R_SHR: begin  // add (R_MUL only), then shift right by one
        hi     <= t[32:1];
        rbit   <= t[0];
        sticky <= sticky | rbit;
      end
      R_RND1: begin  // add the rounding bit; the shift starts with round and sticky clear
        hi     <= t[31:0];
        rbit   <= 1'b0;
        sticky <= 1'b0;
      end
      R_RND2:  hi <= t[31:0];
      default: hi <= hi;
    endcase
  end

  assign done = (state == R_DONE);
  // ReLU clamps a negative value to 0; saturation clamps a value above 127.
  assign result = hi[31] ? 8'd0 : ((|hi[30:7]) ? 8'd127 : {1'b0, hi[6:0]});

  wire _unused = &{m[31], add_x[0], 1'b0};

endmodule

`default_nettype wire
