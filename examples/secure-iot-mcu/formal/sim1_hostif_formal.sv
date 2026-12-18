// SPDX-License-Identifier: Apache-2.0
// sim1_hostif_formal: formal harness of the pilot host interface, sim1_hostif with its
// generated register block (BLK-pilot-hostif; the pin protocol of VP-047). The RTL
// is instantiated unchanged and checked from its ports, for every behaviour of the host and
// of the two blocks behind it: every input below is free.
`default_nettype none

module sim1_hostif_formal (
    input wire        clk,
    input wire        rst_n,
    input wire [ 7:0] ui_in,
    input wire [ 7:0] uio_in,
    input wire        mac_o_ready,
    input wire [ 7:0] mac_i,
    input wire        mac_i_valid,
    input wire [31:0] acc_i,
    input wire        aes_o_ready,
    input wire [ 7:0] aes_i,
    input wire        aes_i_valid
);

  wire [7:0] uo_out;
  wire [7:0] uio_out;
  wire [7:0] uio_oe;
  wire [7:0] mac_o;
  wire       mac_o_valid;
  wire       mac_i_ready;
  wire [7:0] aes_o;
  wire       aes_o_valid;
  wire       aes_i_ready;

  sim1_hostif dut (
      .clk        (clk),
      .rst_n      (rst_n),
      .ui_in      (ui_in),
      .uo_out     (uo_out),
      .uio_in     (uio_in),
      .uio_out    (uio_out),
      .uio_oe     (uio_oe),
      .mac_o      (mac_o),
      .mac_o_valid(mac_o_valid),
      .mac_o_ready(mac_o_ready),
      .mac_i      (mac_i),
      .mac_i_valid(mac_i_valid),
      .mac_i_ready(mac_i_ready),
      .acc_i      (acc_i),
      .aes_o      (aes_o),
      .aes_o_valid(aes_o_valid),
      .aes_o_ready(aes_o_ready),
      .aes_i      (aes_i),
      .aes_i_valid(aes_i_valid),
      .aes_i_ready(aes_i_ready)
  );

  // The pins of tile-integration.md.
  wire out_ready = uio_in[3];
  wire in_ready = uio_out[1];
  wire out_valid = uio_out[2];
  wire st_idle = uio_out[4];
  wire st_done = uio_out[5];
  wire st_test = uio_out[6];

  // ---------------------------------------------------------------- environment
  reg f_past_valid = 1'b0;
  always @(posedge clk) f_past_valid <= 1'b1;

  initial assume (!rst_n);  // start in reset

  // ---------------------------------------------------------------- properties
  always @(posedge clk) begin
    // Pin directions never change, and the tile never drives an input pin.
    assert (uio_oe == 8'h76);
    assert ((uio_out & 8'h89) == 8'h00);
    // The two blocks carry the same bytes; a byte is offered to one block at a time and
    // taken from one block at a time.
    assert (mac_o == aes_o);
    assert (!(mac_o_valid && aes_o_valid));
    assert (!(mac_i_ready && aes_i_ready));
    // STATUS: a test read-out is never in progress while the tile is idle, and a block is
    // offered a byte only inside a command.
    assert (!(st_idle && st_test));
    if (mac_o_valid || aes_o_valid) assert (!st_idle);

    if (f_past_valid && !$past(rst_n)) begin
      // Reset state: STATUS reads 0x1, nothing is offered, a byte can be taken.
      assert (st_idle && !st_done && !st_test && !out_valid && in_ready);
      assert (!mac_o_valid && !aes_o_valid);
    end

    if (f_past_valid && $past(rst_n) && rst_n) begin
      // valid/ready on the output pins: a byte offered and not taken stays, unchanged.
      if ($past(out_valid && !out_ready)) assert (out_valid && uo_out == $past(uo_out));
      // A command is reported done only when its last result byte has left the tile.
      if ($rose(st_done)) assert (!out_valid && !st_test);
    end
  end

  // ---------------------------------------------------------------- covers
  always @(posedge clk) begin
    if (f_past_valid && $past(rst_n) && rst_n) begin
      cover (st_done && st_idle);                 // a command ran to its end
      cover (st_test && aes_o_valid);             // a test read-out routed to the AES core
      cover ($past(out_valid && !out_ready) && out_valid && out_ready);  // a stalled byte leaves
      cover ($fell(st_test) && st_done);          // a test read-out finished
    end
  end

endmodule

`default_nettype wire
