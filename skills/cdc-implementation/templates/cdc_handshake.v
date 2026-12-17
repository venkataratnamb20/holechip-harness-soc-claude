// SPDX-License-Identifier: Apache-2.0
// cdc_handshake: two-phase request/acknowledge crossing for a multi-bit word that changes
// rarely (S5 CDC Synchronizer `handshake`). Template of the npu plugin's cdc-implementation
// skill. The source holds the word stable from the request until the acknowledge returns, so
// only req and ack are synchronized; the data bits are sampled when they cannot change.
// Throughput: one word per about four cycles of the slower clock; use cdc_async_fifo for
// streams.
`default_nettype none

module cdc_handshake #(
    parameter integer WIDTH = 8
) (
    input  wire             clk_src,
    input  wire             rst_src_n,
    input  wire             src_valid,
    output wire             src_ready,  // high when a new word may be launched
    input  wire [WIDTH-1:0] src_data,
    input  wire             clk_dst,
    input  wire             rst_dst_n,
    output reg              dst_valid,  // one destination cycle per word
    output reg  [WIDTH-1:0] dst_data
);

  // Every signal is declared before its first use (Verilator USEBEFOREDECL, Icarus).
  reg             req_src;   // toggles once per word
  reg [WIDTH-1:0] data_src;  // stable from the toggle until the acknowledge returns
  reg [      1:0] ack_sync;  // acknowledge synchronized into clk_src
  reg [      1:0] req_sync;  // request synchronized into clk_dst
  reg             ack_dst;   // the last request taken

  // ---------------------------------------------------------------- source domain
  assign src_ready = (req_src == ack_sync[1]);

  always @(posedge clk_src or negedge rst_src_n) begin
    if (!rst_src_n) begin
      req_src  <= 1'b0;
      data_src <= {WIDTH{1'b0}};
      ack_sync <= 2'b00;
    end else begin
      ack_sync <= {ack_sync[0], ack_dst};
      if (src_valid && src_ready) begin
        req_src  <= ~req_src;
        data_src <= src_data;
      end
    end
  end

  // ---------------------------------------------------------------- destination domain
  always @(posedge clk_dst or negedge rst_dst_n) begin
    if (!rst_dst_n) begin
      req_sync  <= 2'b00;
      ack_dst   <= 1'b0;
      dst_valid <= 1'b0;
      dst_data  <= {WIDTH{1'b0}};
    end else begin
      req_sync  <= {req_sync[0], req_src};
      dst_valid <= (req_sync[1] != ack_dst);
      if (req_sync[1] != ack_dst) begin
        dst_data <= data_src;  // stable: launched two or more destination cycles ago
        ack_dst  <= req_sync[1];
      end
    end
  end

endmodule

`default_nettype wire
