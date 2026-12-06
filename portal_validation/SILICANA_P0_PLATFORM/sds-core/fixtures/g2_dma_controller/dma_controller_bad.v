// Deliberately defective: completion is never emitted.
module dma_controller(input wire clk, input wire rst_n, input wire req,
                      input wire done, output reg busy, output reg completed);
  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin busy <= 1'b0; completed <= 1'b0; end
    else begin
      completed <= 1'b0;
      if (!busy && req) busy <= 1'b1;
      else if (busy && done) begin busy <= 1'b0; completed <= 1'b0; end
    end
  end
endmodule
