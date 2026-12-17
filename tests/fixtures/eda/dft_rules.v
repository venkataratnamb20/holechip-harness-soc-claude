module d (input wire clk, input wire clk2, input wire rst_n, input wire test_mode, input wire en,
          input wire [1:0] a, output reg q_ok, output reg q_sync, output reg q_gated, output reg q_icg,
          output reg q_mux, output reg q_rb, output reg q_div, output wire lat_q, output wire loop_o, output wire und, output wire multi);
  // flop on a declared clock with a port reset
  always @(posedge clk or negedge rst_n) if (!rst_n) q_ok <= 0; else q_ok <= a[0];
  // reset synchronizer drives another flop's async reset (uncontrollable)
  reg r1, r2;
  always @(posedge clk or negedge rst_n) if (!rst_n) begin r1 <= 0; r2 <= 0; end else begin r1 <= 1; r2 <= r1; end
  always @(posedge clk or negedge r2) if (!r2) q_sync <= 0; else q_sync <= a[1];
  // gated clock without bypass
  wire gclk = clk & q_ok;
  always @(posedge gclk) q_gated <= a[0];
  // reset synchronizer output with a test-mode bypass (controllable)
  wire rst_b = test_mode ? rst_n : r2;
  always @(posedge clk or negedge rst_b) if (!rst_b) q_rb <= 0; else q_rb <= a[0];
  // latch-based ICG with test bypass
  reg en_l;
  always @(*) if (!clk) en_l = en | test_mode;
  wire iclk = clk & en_l;
  always @(posedge iclk) q_icg <= a[1];
  // mux bypass
  wire mclk = test_mode ? clk : (clk & en);
  always @(posedge mclk) q_mux <= a[0];
  // divided clock
  reg div;
  always @(posedge clk2) div <= ~div;
  always @(posedge div) q_div <= a[1];
  // latch
  reg lat;
  always @(*) if (en) lat = a[0];
  assign lat_q = lat;
  // combinational loop
  wire l1, l2;
  assign l1 = l2 ^ a[0];
  assign l2 = l1 & a[1];
  assign loop_o = l2;
  // undriven
  wire nod;
  assign und = nod & a[0];
  // multi-driven
  assign multi = a[0];
  assign multi = a[1];
endmodule
