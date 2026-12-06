`timescale 1ns/1ps
module tb_dma;
  reg clk=0; always #5 clk=~clk;
  reg rst_n=0, req=0, done=0;
  wire busy, completed;
  dma_controller dut(.clk(clk),.rst_n(rst_n),.req(req),.done(done),.busy(busy),.completed(completed));
  initial begin
    repeat (2) @(negedge clk);
    rst_n=1;
    req=1; @(negedge clk);
    if (busy !== 1'b1) $fatal(1,"DMA did not enter busy state");
    req=0; done=1; @(negedge clk);
    if (busy !== 1'b0 || completed !== 1'b1) $fatal(1,"DMA completion failed");
    done=0; @(negedge clk);
    if (completed !== 1'b0) $fatal(1,"Completion pulse not one cycle");
    $display("TB_DMA_PASS"); $finish;
  end
endmodule
