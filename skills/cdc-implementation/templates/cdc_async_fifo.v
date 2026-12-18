// SPDX-License-Identifier: Apache-2.0
// cdc_async_fifo: asynchronous FIFO with gray-coded pointers (S5 CDC Synchronizer
// `async-fifo`). Template of the soc plugin's cdc-implementation skill, after C. E. Cummings,
// "Simulation and Synthesis Techniques for Asynchronous FIFO Design" (SNUG 2002, style #1).
// Only the gray pointers cross, each through two flops; one bit changes per increment, so a
// synchronized pointer is either the old or the new value, never a mix. Depth 2^ADDR_W words
// of flops (ADDR_W >= 2); first-word fall-through: rdata is valid whenever rempty is low.
`default_nettype none

module cdc_async_fifo #(
    parameter integer WIDTH  = 8,
    parameter integer ADDR_W = 2
) (
    input  wire             wclk,
    input  wire             wrst_n,
    input  wire             wr_en,   // ignored while wfull
    input  wire [WIDTH-1:0] wdata,
    output wire             wfull,
    input  wire             rclk,
    input  wire             rrst_n,
    input  wire             rd_en,   // ignored while rempty
    output wire [WIDTH-1:0] rdata,
    output wire             rempty
);

  localparam integer DEPTH = 1 << ADDR_W;
  localparam integer PW = ADDR_W + 1;  // pointer width: one extra bit tells full from empty

  reg [WIDTH-1:0] mem[0:DEPTH-1];

  // Every signal is declared before its first use (Verilator USEBEFOREDECL, Icarus).
  reg  [PW-1:0] wbin, wgray;
  reg  [PW-1:0] wq1_rgray, wq2_rgray;  // read pointer synchronized into wclk
  reg           wfull_q;
  reg  [PW-1:0] rbin, rgray;
  reg  [PW-1:0] rq1_wgray, rq2_wgray;  // write pointer synchronized into rclk
  reg           rempty_q;

  // ---------------------------------------------------------------- write domain
  wire          wpush = wr_en & ~wfull_q;
  wire [PW-1:0] wbin_next = wbin + {{ADDR_W{1'b0}}, wpush};
  wire [PW-1:0] wgray_next = (wbin_next >> 1) ^ wbin_next;
  wire [PW-1:0] rgray_full = {~wq2_rgray[PW-1:PW-2], wq2_rgray[PW-3:0]};

  always @(posedge wclk or negedge wrst_n) begin
    if (!wrst_n) begin
      wbin      <= {PW{1'b0}};
      wgray     <= {PW{1'b0}};
      wq1_rgray <= {PW{1'b0}};
      wq2_rgray <= {PW{1'b0}};
      wfull_q   <= 1'b0;
    end else begin
      wbin      <= wbin_next;
      wgray     <= wgray_next;
      wq1_rgray <= rgray;
      wq2_rgray <= wq1_rgray;
      wfull_q   <= (wgray_next == rgray_full);
    end
  end

  always @(posedge wclk) begin
    if (wpush) mem[wbin[ADDR_W-1:0]] <= wdata;
  end

  assign wfull = wfull_q;

  // ---------------------------------------------------------------- read domain
  wire          rpop = rd_en & ~rempty_q;
  wire [PW-1:0] rbin_next = rbin + {{ADDR_W{1'b0}}, rpop};
  wire [PW-1:0] rgray_next = (rbin_next >> 1) ^ rbin_next;

  always @(posedge rclk or negedge rrst_n) begin
    if (!rrst_n) begin
      rbin      <= {PW{1'b0}};
      rgray     <= {PW{1'b0}};
      rq1_wgray <= {PW{1'b0}};
      rq2_wgray <= {PW{1'b0}};
      rempty_q  <= 1'b1;
    end else begin
      rbin      <= rbin_next;
      rgray     <= rgray_next;
      rq1_wgray <= wgray;
      rq2_wgray <= rq1_wgray;
      rempty_q  <= (rgray_next == rq2_wgray);
    end
  end

  assign rdata  = mem[rbin[ADDR_W-1:0]];
  assign rempty = rempty_q;

endmodule

`default_nettype wire
