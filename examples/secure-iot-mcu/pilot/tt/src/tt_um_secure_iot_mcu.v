/*
 * SIM-1 pilot tile: a four-lane INT8 MAC slice of the NPU and an 8-bit serial AES-128 core
 * behind a byte-wide host interface (the secure-iot-mcu example of the npu plugin).
 * Tile top from the Tiny Tapeout sky130 Verilog template (Apache-2.0, see NOTICE).
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none

module tt_um_secure_iot_mcu (
    input  wire [7:0] ui_in,    // Dedicated inputs: byte from the host
    output wire [7:0] uo_out,   // Dedicated outputs: byte to the host
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock: clk_pilot, 25 MHz
    input  wire       rst_n     // reset_n - low to reset
);

  // rst_pilot_n: asserted by the rst_n pin, released on clk. uio[7] is the test-mode pin: held
  // high in scan test, it lets the rst_n pin reset every flop directly; low in normal use.
  wire test_mode = uio_in[7];
  wire rst_pilot_n;

  sim1_reset_sync u_rst (
      .clk        (clk),
      .rst_async_n(rst_n),
      .test_mode  (test_mode),
      .rst_sync_n (rst_pilot_n)
  );

  // BLK-pilot-hostif to BLK-pilot-mac
  wire [ 7:0] mac_data;
  wire        mac_data_valid;
  wire        mac_data_ready;
  wire [ 7:0] mac_res;
  wire        mac_res_valid;
  wire        mac_res_ready;
  wire [31:0] mac_acc;
  // BLK-pilot-hostif to BLK-pilot-aes
  wire [ 7:0] aes_data;
  wire        aes_data_valid;
  wire        aes_data_ready;
  wire [ 7:0] aes_res;
  wire        aes_res_valid;
  wire        aes_res_ready;

  sim1_hostif u_hostif (
      .clk        (clk),
      .rst_n      (rst_pilot_n),
      .ui_in      (ui_in),
      .uo_out     (uo_out),
      .uio_in     (uio_in),
      .uio_out    (uio_out),
      .uio_oe     (uio_oe),
      .mac_o      (mac_data),
      .mac_o_valid(mac_data_valid),
      .mac_o_ready(mac_data_ready),
      .mac_i      (mac_res),
      .mac_i_valid(mac_res_valid),
      .mac_i_ready(mac_res_ready),
      .acc_i      (mac_acc),
      .aes_o      (aes_data),
      .aes_o_valid(aes_data_valid),
      .aes_o_ready(aes_data_ready),
      .aes_i      (aes_res),
      .aes_i_valid(aes_res_valid),
      .aes_i_ready(aes_res_ready)
  );

  sim1_mac u_mac (
      .clk         (clk),
      .rst_n       (rst_pilot_n),
      .data_i      (mac_data),
      .data_i_valid(mac_data_valid),
      .data_i_ready(mac_data_ready),
      .res_o       (mac_res),
      .res_o_valid (mac_res_valid),
      .res_o_ready (mac_res_ready),
      .acc_o       (mac_acc)
  );

  sim1_aes u_aes (
      .clk         (clk),
      .rst_n       (rst_pilot_n),
      .data_i      (aes_data),
      .data_i_valid(aes_data_valid),
      .data_i_ready(aes_data_ready),
      .data_o      (aes_res),
      .data_o_valid(aes_res_valid),
      .data_o_ready(aes_res_ready)
  );

  // List all unused inputs to prevent warnings
  wire _unused = &{ena, 1'b0};

endmodule

`default_nettype wire
