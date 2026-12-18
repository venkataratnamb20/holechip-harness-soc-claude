// SPDX-License-Identifier: Apache-2.0
// sim1_hostif: the pilot host interface (BLK-pilot-hostif): the byte-command decoder and
// sequencer (sub-block cmd) and the test-mode read-out multiplexer (sub-block testmux).
//
// Pins (docs/design/tile-integration.md):
//   ui_in[7:0]  byte from the host           uo_out[7:0]  byte to the host
//   uio[0] in   in_valid: ui_in holds a byte  uio[1] out   in_ready: the byte is taken
//   uio[2] out  out_valid: uo_out holds a byte uio[3] in   out_ready: the host takes it
//   uio[4] out  STATUS.IDLE   uio[5] out  STATUS.DONE   uio[6] out  STATUS.TEST
//   uio[7] in   test_mode, used by the reset synchronizer in the tile top only
// A byte moves on a rising clock edge where valid and ready are both high.
//
// A command is its opcode (isa.md: 0x60 PILOT.LOADW, 0x61 PILOT.MAC, 0x62 PILOT.AES, 0x63
// PILOT.TEST) followed by its operand bytes. The opcode is written to the CMD register and the
// select byte of PILOT.TEST to TESTSEL, both in the generated register block, over its APB
// port. The frame is then passed to the block that runs it: PILOT.AES and the AES state
// read-out (TESTSEL 1) to BLK-pilot-aes, everything else to BLK-pilot-mac. A block holds its
// ready low from the last byte of a frame until it has finished; ready high again ends the
// frame and sets STATUS.DONE. Result bytes go to the host through one output register; for
// the accumulator read-out (TESTSEL 0) the test multiplexer takes them from acc_i, least
// significant byte first, while BLK-pilot-mac paces the bytes on mac_i.
`default_nettype none

module sim1_hostif (
    input  wire        clk,
    input  wire        rst_n,        // rst_pilot_n: asserted asynchronously, released on clk
    input  wire [ 7:0] ui_in,        // Tiny Tapeout input pins
    output wire [ 7:0] uo_out,       // Tiny Tapeout output pins
    input  wire [ 7:0] uio_in,       // Tiny Tapeout bidirectional pins: input path
    output wire [ 7:0] uio_out,      //   output path
    output wire [ 7:0] uio_oe,       //   output enables, 1 = output
    output wire [ 7:0] mac_o,        // bytes to the MAC slice
    output wire        mac_o_valid,
    input  wire        mac_o_ready,
    input  wire [ 7:0] mac_i,        // results from the MAC slice
    input  wire        mac_i_valid,
    output wire        mac_i_ready,
    input  wire [31:0] acc_i,        // accumulator for the test multiplexer
    output wire [ 7:0] aes_o,        // bytes to the AES core
    output wire        aes_o_valid,
    input  wire        aes_o_ready,
    input  wire [ 7:0] aes_i,        // bytes from the AES core
    input  wire        aes_i_valid,
    output wire        aes_i_ready
);

  localparam [2:0] H_IDLE = 3'd0;   // wait for an opcode (APB setup phase of the CMD write)
  localparam [2:0] H_CMDW = 3'd1;   // APB access phase: CMD takes the opcode
  localparam [2:0] H_SEL = 3'd2;    // PILOT.TEST: wait for the select byte (APB setup phase)
  localparam [2:0] H_SELW = 3'd3;   // APB access phase: TESTSEL takes the select
  localparam [2:0] H_OP = 3'd4;     // send the opcode to the block
  localparam [2:0] H_OPSEL = 3'd5;  // send the select to the block
  localparam [2:0] H_BODY = 3'd6;   // pass the operand bytes
  localparam [2:0] H_WAIT = 3'd7;   // the block runs; pass its result bytes

  localparam [1:0] ADDR_CMD = 2'd0;
  localparam [1:0] ADDR_TESTSEL = 2'd2;

  reg  [2:0] state;
  reg  [7:0] byte_q;  // byte taken from the pins
  reg        byte_v;
  reg  [7:0] out_q;   // byte for the pins
  reg        out_v;
  reg        done;    // STATUS.DONE: the last command has finished
  reg  [1:0] idx;     // byte of acc_i in the accumulator read-out

  wire       in_valid = uio_in[0];
  wire       out_ready = uio_in[3];

  // ---------------------------------------------------------------- registers (generated)
  wire [7:0] cmd_q;
  wire [7:0] testsel_q;
  wire [7:0] prdata;
  wire       pready;
  wire       pslverr;
  wire       st_idle = (state == H_IDLE) && !byte_v;
  wire       st_test;
  wire       sel_phase = (state == H_SEL) || (state == H_SELW);

  pilot_hostif_regs u_regs (
      .pclk     (clk),
      .presetn  (rst_n),
      .psel     ((((state == H_IDLE) || (state == H_SEL)) && byte_v) || (state == H_CMDW) || (state == H_SELW)),
      .penable  ((state == H_CMDW) || (state == H_SELW)),
      .pwrite   (1'b1),
      .paddr    (sel_phase ? ADDR_TESTSEL : ADDR_CMD),
      .pwdata   (byte_q),
      .prdata   (prdata),
      .pready   (pready),
      .pslverr  (pslverr),
      .cmd_q    (cmd_q),
      .status_i ({5'b00000, st_test, done, st_idle}),
      .testsel_q(testsel_q)
  );

  // ---------------------------------------------------------------- decoder and sequencer
  wire       op_valid = (byte_q[7:2] == 6'b011000);  // 0x60 to 0x63, seen in H_CMDW
  wire       is_test = (cmd_q[1:0] == 2'b11);
  wire       to_aes = (cmd_q[1:0] == 2'b10) || (is_test && (testsel_q[3:0] == 4'd1));
  wire       acc_sel = is_test && (testsel_q[3:0] == 4'd0);
  wire       blk_ready = to_aes ? aes_o_ready : mac_o_ready;
  wire       blk_valid = (state == H_OP) || (state == H_OPSEL) || ((state == H_BODY) && byte_v);
  wire [7:0] blk_data = (state == H_OP) ? cmd_q : ((state == H_OPSEL) ? testsel_q : byte_q);
  wire       src_valid = to_aes ? aes_i_valid : mac_i_valid;
  wire       out_free = !out_v || out_ready;
  wire       capture = src_valid && out_free;
  wire       consume = (state == H_CMDW) || (state == H_SELW) || ((state == H_BODY) && byte_v && blk_ready);
  wire       in_ready = !byte_v || consume;

  assign st_test = is_test && (state != H_IDLE) && (state != H_CMDW);

  assign mac_o = blk_data;
  assign aes_o = blk_data;
  assign mac_o_valid = blk_valid && !to_aes;
  assign aes_o_valid = blk_valid && to_aes;
  assign mac_i_ready = out_free && !to_aes;
  assign aes_i_ready = out_free && to_aes;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state  <= H_IDLE;
      byte_v <= 1'b0;
      out_v  <= 1'b0;
      done   <= 1'b0;
      idx    <= 2'd0;
    end else begin
      if (in_valid && in_ready) byte_v <= 1'b1;
      else if (consume) byte_v <= 1'b0;

      if (capture) begin
        out_v <= 1'b1;
        idx   <= idx + 2'd1;
      end else if (out_ready) out_v <= 1'b0;

      case (state)
        H_IDLE: begin
          if (byte_v) state <= H_CMDW;
        end
        H_CMDW: begin
          if (!op_valid) state <= H_IDLE;  // not a pilot command: ignored
          else begin
            done  <= 1'b0;
            state <= (byte_q[1:0] == 2'b11) ? H_SEL : H_OP;
          end
        end
        H_SEL: begin
          if (byte_v) state <= H_SELW;
        end
        H_SELW:  state <= H_OP;
        H_OP: begin
          idx <= 2'd0;
          if (blk_ready) state <= is_test ? H_OPSEL : H_BODY;
        end
        H_OPSEL: begin
          if (blk_ready) state <= H_BODY;
        end
        H_BODY: begin
          if (!blk_ready) state <= H_WAIT;
        end
        default: begin  // H_WAIT
          if (blk_ready && !out_v && !src_valid) begin
            done  <= 1'b1;
            state <= H_IDLE;
          end
        end
      endcase
    end
  end

  // Data registers: written before they are read, so they need no reset.
  always @(posedge clk) begin
    if (in_valid && in_ready) byte_q <= ui_in;
    if (capture) out_q <= acc_sel ? acc_i[8*idx+:8] : (to_aes ? aes_i : mac_i);
  end

  // ---------------------------------------------------------------- pins
  assign uo_out  = out_q;
  assign uio_out = {1'b0, st_test, done, st_idle, 1'b0, out_v, in_ready, 1'b0};
  assign uio_oe  = 8'b0111_0110;

  wire _unused = &{uio_in[7:4], uio_in[2:1], prdata, pready, pslverr, cmd_q[7:2], testsel_q[7:4], 1'b0};

endmodule

`default_nettype wire
