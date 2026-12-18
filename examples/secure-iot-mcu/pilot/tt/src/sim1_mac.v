// SPDX-License-Identifier: Apache-2.0
// sim1_mac: the pilot MAC slice (BLK-pilot-mac): the 32-byte buffer, four INT8 MAC lanes with
// INT32 accumulators, requantisation and ReLU, and the sequencer of one pilot step.
//
// Ports are those of microarch-spec.md: data_i and res_o are byte streams with valid/ready,
// acc_o is the accumulator read-out. BLK-pilot-hostif sends each command as a frame on data_i,
// the opcode of isa.md first:
//
//   0x60 PILOT.LOADW  count, then count bytes: shift them into the buffer and fill the rest
//                     with zeros, so the buffer always holds 32 defined bytes. Bytes 2p and
//                     2p + 1 are the weight and the activation of pair p (0 to 15).
//   0x61 PILOT.MAC    lanes, multiplier (4 bytes, least significant first), shift: add the 16
//                     products of the buffer to the lanes, pair p to lane p modulo 4 (the
//                     buffer keeps its bytes). lanes = 0 keeps the sums for the next step;
//                     lanes = 1 to 4 requantises lanes 0 to lanes - 1 with the multiplier and
//                     the shift, sends one result byte per lane on res_o and clears all four.
//   0x63 PILOT.TEST   select: 0 presents the four accumulators on acc_o, one lane per four
//                     res_o handshakes (BLK-pilot-hostif picks the bytes from acc_o);
//                     2 sends the 32 buffer bytes on res_o. Both leave the contents unchanged.
//
// data_i_ready is low from the last byte of a frame until the command has finished and its
// result bytes are taken: that is how BLK-pilot-hostif sees the end of a frame.
`default_nettype none

module sim1_mac (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [ 7:0] data_i,        // command frames: weight and activation bytes
    input  wire        data_i_valid,
    output wire        data_i_ready,
    output wire [ 7:0] res_o,         // requantised results; buffer bytes in a test read-out
    output wire        res_o_valid,
    input  wire        res_o_ready,
    output wire [31:0] acc_o          // accumulator of the lane at the head of the ring
);

  localparam [7:0] OP_LOADW = 8'h60;
  localparam [7:0] OP_MAC = 8'h61;
  localparam [7:0] OP_TEST = 8'h63;

  localparam [3:0] S_FLUSH = 4'd0;   // clear the lanes: after reset and after a requantised step
  localparam [3:0] S_IDLE = 4'd1;    // wait for an opcode
  localparam [3:0] S_LCNT = 4'd2;    // PILOT.LOADW: the byte count
  localparam [3:0] S_LOAD = 4'd3;    // the host's bytes
  localparam [3:0] S_FILL = 4'd4;    // zeros up to 32 bytes
  localparam [3:0] S_LANES = 4'd5;   // PILOT.MAC: the lane count
  localparam [3:0] S_MUL = 4'd6;     // four multiplier bytes
  localparam [3:0] S_SHIFT = 4'd7;   // the shift
  localparam [3:0] S_RUN = 4'd8;     // 32 cycles: 16 pairs through the multiplier
  localparam [3:0] S_RQ = 4'd9;      // start the requantisation of the lane at the head
  localparam [3:0] S_RQW = 4'd10;    // wait for it
  localparam [3:0] S_OUT = 4'd11;    // result byte on res_o
  localparam [3:0] S_TSEL = 4'd12;   // PILOT.TEST: the select byte
  localparam [3:0] S_DUMPA = 4'd13;  // accumulators on acc_o, 16 handshakes
  localparam [3:0] S_DUMPB = 4'd14;  // buffer bytes on res_o, 32 handshakes

  reg  [ 3:0] state;
  reg  [ 5:0] cnt;      // bytes, cycles or handshakes left in the state
  reg  [ 5:0] n;        // host bytes left in S_LOAD
  reg  [ 2:0] lanes;    // lanes to requantise, 0 to 4
  reg  [ 1:0] lane_i;   // lanes already turned out of the head

  wire [ 7:0] buf_head;
  wire [ 7:0] buf_next;
  wire        rq_done;
  wire [ 7:0] rq_result;

  wire        take = data_i_valid & data_i_ready;
  wire        give = res_o_valid & res_o_ready;
  // A count above 32 loads 32 bytes; a count of 0 only fills the buffer with zeros.
  wire        over = (|data_i[7:6]) | (data_i[5] & (|data_i[4:0]));
  wire [ 5:0] count = over ? 6'd32 : data_i[5:0];
  wire [ 2:0] lanes_in = data_i[2] ? 3'd4 : {1'b0, data_i[1:0]};
  wire        last_lane = ({1'b0, lane_i} + 3'd1) == lanes;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state  <= S_FLUSH;
      cnt    <= 6'd0;
      n      <= 6'd0;
      lanes  <= 3'd0;
      lane_i <= 2'd0;
    end else begin
      case (state)
        S_FLUSH: begin
          lane_i <= lane_i + 2'd1;
          if (lane_i == 2'd3) state <= S_IDLE;
        end
        S_IDLE: begin
          if (take) begin
            case (data_i)
              OP_LOADW: state <= S_LCNT;
              OP_MAC:   state <= S_LANES;
              OP_TEST:  state <= S_TSEL;
              default:  state <= S_IDLE;
            endcase
          end
        end
        S_LCNT: begin
          if (take) begin
            n     <= count;
            cnt   <= 6'd32;
            state <= (count == 6'd0) ? S_FILL : S_LOAD;
          end
        end
        S_LOAD: begin
          if (take) begin
            n   <= n - 6'd1;
            cnt <= cnt - 6'd1;
            if (n == 6'd1) state <= S_FILL;
          end
        end
        S_FILL: begin
          if (cnt == 6'd0) state <= S_IDLE;
          else cnt <= cnt - 6'd1;
        end
        S_LANES: begin
          if (take) begin
            lanes <= lanes_in;
            cnt   <= 6'd4;
            state <= S_MUL;
          end
        end
        S_MUL: begin
          if (take) begin
            cnt <= cnt - 6'd1;
            if (cnt == 6'd1) state <= S_SHIFT;
          end
        end
        S_SHIFT: begin
          if (take) begin
            cnt   <= 6'd32;
            state <= S_RUN;
          end
        end
        S_RUN: begin
          cnt <= cnt - 6'd1;
          if (cnt == 6'd1) begin
            lane_i <= 2'd0;
            state  <= (lanes == 3'd0) ? S_IDLE : S_RQ;
          end
        end
        S_RQ: state <= S_RQW;
        S_RQW: begin
          if (rq_done) state <= S_OUT;
        end
        S_OUT: begin
          if (give) begin
            lane_i <= lane_i + 2'd1;
            if (!last_lane) state <= S_RQ;
            else state <= (lane_i == 2'd3) ? S_IDLE : S_FLUSH;
          end
        end
        S_TSEL: begin
          if (take) begin
            cnt   <= data_i[1] ? 6'd32 : 6'd16;
            state <= data_i[1] ? S_DUMPB : S_DUMPA;
          end
        end
        S_DUMPA, S_DUMPB: begin
          if (give) begin
            cnt <= cnt - 6'd1;
            if (cnt == 6'd1) state <= S_IDLE;
          end
        end
        default: state <= S_IDLE;
      endcase
    end
  end

  assign data_i_ready = (state == S_IDLE) || (state == S_LCNT) || (state == S_LOAD) ||
      (state == S_LANES) || (state == S_MUL) || (state == S_SHIFT) || (state == S_TSEL);
  assign res_o_valid = (state == S_OUT) || (state == S_DUMPA) || (state == S_DUMPB);
  assign res_o = (state == S_OUT) ? rq_result : buf_head;

  // ---------------------------------------------------------------- buffer (sub-block buf)
  wire buf_shift = ((state == S_LOAD) && take) || ((state == S_FILL) && (cnt != 6'd0)) ||
      (state == S_RUN) || ((state == S_DUMPB) && give);
  wire [7:0] buf_din = (state == S_LOAD) ? data_i : ((state == S_FILL) ? 8'd0 : buf_head);

  sim1_mac_buf u_buf (
      .clk  (clk),
      .shift(buf_shift),
      .din  (buf_din),
      .head (buf_head),
      .next (buf_next)
  );

  // ---------------------------------------------------------------- lanes (sub-block lanes)
  // In S_RUN the buffer shifts one byte per cycle, so a pair is at the head on even counts.
  wire lane_step = (state == S_FLUSH) || ((state == S_RUN) && !cnt[0]) ||
      ((state == S_OUT) && give) || ((state == S_DUMPA) && give && (cnt[1:0] == 2'b01));
  wire lane_clr = (state == S_FLUSH) || (state == S_OUT);
  // In the read-out the lanes turn unchanged: the product is forced to zero.
  wire [7:0] lane_b = (state == S_DUMPA) ? 8'd0 : buf_next;

  sim1_mac_lanes u_lanes (
      .clk (clk),
      .step(lane_step),
      .clr (lane_clr),
      .a   (buf_head),
      .b   (lane_b),
      .head(acc_o)
  );

  // ---------------------------------------------------------------- requantise (sub-block rq)
  sim1_mac_rq u_rq (
      .clk   (clk),
      .rst_n (rst_n),
      .ld_m  ((state == S_MUL) && take),
      .ld_s  ((state == S_SHIFT) && take),
      .din   (data_i),
      .start (state == S_RQ),
      .acc   (acc_o),
      .done  (rq_done),
      .result(rq_result)
  );

endmodule

`default_nettype wire
