# SILICANA RESEARCH EU:UART_TX ELABORATION

## 1. EU scope and SDS requirement-to-design allocation

**EU:UART_TX** is the transmit datapath and local FIFO control unit. Its scope is bounded to the TX subfunction only; integration, receiver, clock generation, and pin override are excluded.

Requirement-to-design allocation mapping every REQ ID from the SDS:

| REQ ID | Requirement Statement | Design Allocation |
|--------|----------------------|-------------------|
| REQ:TX_FRAME | UART transmit framing: idle at 1, start 0, eight data LSB first, optional parity, stop 1 | Block:TX_SERIALIZER implements frame assembly per IF:TX_PIN contract |
| REQ:TX_PARITY | Configurable parity absent or one odd/even parity bit after eight data bits and before stop | Block:TX_SERIALIZER supports parity insertion control via IF:TX_CONFIG |
| REQ:TX_FIFO | WDATA writes enqueue bytes into a 32-byte FIFO; transmitter consumes queued bytes in order | Block:TX_FIFO provides 32-byte logical capacity with FIFO ordering |
| REQ:TX_DISABLE | While TX disabled, enqueued bytes remain buffered and transmit once TX is enabled | Block:TX_FIFO retains data across TX enable/disable transitions |
| REQ:TX_DONE | tx_done raised only after final byte fully completes transmission; distinct from tx_empty | Block:TX_SERIALIZER asserts tx_done after final stop-bit; Block:TX_FIFO provides tx_empty level |
| REQ:TX_STATUS | tx_watermark persistent level when FIFO depth below configured watermark; tx_empty persists while FIFO empty, independently of tx_done | Block:TX_FIFO provides tx_watermark and tx_empty level outputs per IF:TX_EVENTS |

Constraints allocated to EU:UART_TX:

| Constraint ID | Constraint Statement | Design Implication |
|---------------|----------------------|-------------------|
| CON:TX_BIT_TIMING | Serializer advances one bit per baud tick on baud clock boundaries | Interface IF:BAUD provides one-bit-time tick; NCO implementation external |
| CON:TX_FIFO_DEPTH | Transmit queue capacity is 32 bytes | Block:TX_FIFO logical function is 32-byte depth |

Interface allocations from SDS:

| Interface ID | Contract | Design Responsibility |
|--------------|----------|----------------------|
| IF:TX_WRITES | Accepted bytes enqueue in order; input 8-bit byte on accepted WDATA write | Block:TX_FIFO enqueue logic; abstract boundary |
| IF:TX_CONFIG | TX enable, parity enable, parity selection odd/even | Block:TX_FIFO and Block:TX_SERIALIZER configuration inputs |
| IF:BAUD | One-bit-time tick derived from baud generator | Block:TX_SERIALIZER advances on tick |
| IF:TX_PIN | UART tx output pin: 0 start, eight data LSB first, optional parity, 1 stop, idle high | Block:TX_SERIALIZER drives output |
| IF:TX_EVENTS | tx_done after final frame completion; tx_watermark level; tx_empty level | Block:TX_FIFO provides status outputs |

## 2. Proposed architecture: block responsibilities, datapaths, controls, and concrete behavior

**Block:TX_FIFO** (32-byte logical function):
- Write port: accepts 8-bit WDATA when TX is enabled and FIFO not full; enqueues in order
- Read/consume port: serializer drains bytes sequentially; FIFO level decrements on each byte start of transmission
- Status outputs: tx_empty (level 0), tx_watermark (level below configured threshold)
- Behavior when disabled: enqueued bytes buffered; no serial frames emitted until TX enabled
- Full policy: writes when FIFO at 32 bytes are excluded from scope; behavior must be called out in verification

**Block:TX_SERIALIZER** (start/data/optional parity/stop serializer):
- Advances one frame bit per baud tick from IF:BAUD
- Frame assembly per IF:TX_PIN contract: idle high; start bit 0; eight data bits LSB first; optional parity bit (odd/even per IF:TX_CONFIG); stop bit 1
- Parity insertion: if enabled, parity bit transmitted between last data bit and stop bit; parity bit not counted in data bit order
- tx_done assertion: after final stop bit of last transmitted byte completes; distinct from tx_empty
- Idle state: TX pin drives 1 (high) when no frame in progress

**Control datapath**:
- TX enable signal from IF:TX_CONFIG gates serializer operation
- Parity enable and selection (odd/even) from IF:TX_CONFIG control parity insertion
- Baud tick from IF:BAUD advances serializer state machine
- FIFO consume: each byte transmission decrements FIFO level; next byte enqueued when previous frame completes

**Concrete behavior to satisfy requirements**:
- REQ:TX_FRAME: serializer outputs frame per IF:TX_PIN contract; verification against bit-accurate golden frame oracle
- REQ:TX_PARITY: parity bit inserted after data bits and before stop when enabled; golden oracle checks disabled/odd/even for representative bytes
- REQ:TX_FIFO: WDATA writes enqueue in order; FIFO directed tests cover enqueue order, 32-byte capacity, sequential transmission
- REQ:TX_DISABLE: disabled TX retains enqueued data; disable, enqueue multiple bytes, check no serial frames until enabled
- REQ:TX_DONE: tx_done raised after final byte's final stop-bit; cannot precede stop-bit completion; differentiated from tx_empty
- REQ:TX_STATUS: tx_watermark level when FIFO depth below configured watermark; tx_empty persists while FIFO empty, independently of tx_done

## 3. Proposed internal interfaces: direction, semantics, transfer timing, reset/enable behavior

**IF:TX_WRITES** (abstract WDATA-to-TX FIFO enqueue boundary):
- Direction: source → EU:UART_TX (write port)
- Semantics: accepted 8-bit byte enqueues into TX_FIFO in order
- Transfer timing: write accepted when TX enabled and FIFO not full; concrete bus protocol out of scope
- Reset/enable: FIFO clears on appropriate reset; writes have no effect when TX disabled per REQ:TX_DISABLE (bytes buffered)

**IF:TX_CONFIG** (transmit enable and optional parity configuration):
- Direction: source → EU:UART_TX
- Inputs: TX enable (boolean), parity enable (boolean), parity selection (odd/even)
- Semantics: configuration change during active frame is unresolved per SDS contract; takes effect at next byte boundary
- Reset/enable: default state per supplier; engineering proposal defines initial values

**IF:BAUD** (baud-bit tick input):
- Direction: external → EU:UART_TX
- Semantics: one-bit-time tick derived from baud generator; advances serializer one frame bit
- Transfer timing: tick edge-triggered; serializer state machine advances on rising edge
- Reset/enable: tick independent of TX enable; serializer holds idle when TX disabled

**IF:TX_PIN** (UART tx output pin):
- Direction: EU:UART_TX → external pin
- Semantics: serial data output; idle high; start 0; eight data LSB first; optional parity; stop 1
- Concrete behavior: driven by Block:TX_SERIALIZER; pin value valid after serializer state machine advances

**IF:TX_EVENTS** (TX status events and watermark outputs):
- Direction: EU:UART_TX → external consumers
- Outputs: tx_done event, tx_watermark level, tx_empty level
- Semantics: tx_done after final byte completes transmission; tx_watermark persistent level when FIFO below watermark; tx_empty while FIFO empty
- Timing: levels reflect current FIFO state; tx_done pulse after final stop-bit

**Mandated external contracts** (from SDS, not to be altered):
- IF:TX_PIN frame format: 0 start, eight data LSB first, optional parity, 1 stop, idle high
- IF:TX_EVENTS outputs: tx_done, tx_watermark, tx_empty
- CON:TX_BIT_TIMING: serializer advances on baud clock boundaries
- CON:TX_FIFO_DEPTH: 32-byte capacity

**Internal choices** (engineering proposal):
- FIFO write acceptance condition: TX enabled AND FIFO not full
- Serializer state machine: advances on baud tick; frame assembly as specified
- tx_done assertion: after final stop-bit completion, not upon FIFO empty
- tx_watermark: persistent level threshold; behavior defined by engineering proposal

## 4. Architectural decision register: each choice, justification, alternative and source constraint; label ENGINEERING_PROPOSAL

| Decision ID | Choice | Justification | Alternative | Source Constraint |
|-------------|--------|---------------|-------------|-------------------|
| ENGINEERING_PROPOSAL:TX_FIFO_DEPTH | 32-byte logical FIFO capacity | SDS constraint CON:TX_FIFO_DEPTH specifies 32 bytes as capacity requirement | 16-byte or 64-byte capacities do not meet stated constraint | CON:TX_FIFO_DEPTH |
| ENGINEERING_PROPOSAL:TX_FIFO_WRITE_ACCEPTANCE | Writes accepted when TX enabled AND FIFO not full | Ensures REQ:TX_FIFO enqueue behavior; aligns with REQ:TX_DISABLE buffering | Writes accepted regardless of TX enable state would violate buffering requirement | REQ:TX_DISABLE |
| ENGINEERING_PROPOSAL:SERIALIZER_IDLE_HIGH | TX pin drives 1 (high) when no frame in progress | Standard UART idle state per IF:TX_PIN contract; simplifies verification | Idle low would contradict IF:TX_PIN frame format specification | IF:TX_PIN |
| ENGINEERING_PROPOSAL:TX_DONE_AFTER_STOP_BIT | tx_done asserted after final stop-bit completion, not upon FIFO empty | Distinguishes tx_done from tx_empty per REQ:TX_DONE; enables correct status differentiation | tx_done asserted when FIFO empty would conflate with tx_empty | REQ:TX_DONE |
| ENGINEERING_PROPOSAL:PARITY_POSITION | Parity bit transmitted between last data bit and stop bit when enabled | Matches REQ:TX_PARITY statement: "after eight data bits and before stop" | Parity after stop bit would contradict REQ:TX_PARITY specification | REQ:TX_PARITY |
| ENGINEERING_PROPOSAL:CONFIG_CHANGE_FRAME_BOUNDARY | Configuration changes (enable, parity) take effect at next byte boundary, not mid-frame | Prevents undefined behavior during active transmission; aligns with IF:TX_CONFIG contract | Immediate configuration change during active frame would risk frame corruption | IF:TX_CONFIG |
| ENGINEERING_PROPOSAL:FIFO_FULL_POLICY_WRITES_EXCLUDED | Writes when FIFO at 32 bytes are out of scope; behavior must be called out in verification | Honors SDS exclusion; avoids specifying full policy beyond capacity | Implementing full/half-full policies would extend beyond bounded research scope | CON:TX_FIFO_DEPTH |
| ENGINEERING_PROPOSAL:BAUD_TICK_INDEPENDENT | Baud tick input independent of TX enable; serializer holds idle when disabled | Allows REQ:TX_DISABLE buffering; tick continues regardless of enable state | Tick gated to TX enable would prevent buffered data transmission on re-enable | IF:BAUD |

## 5. Open questions and assumptions: label UNRESOLVED, list consequences for dependent behavior

**UNRESOLVED: FIFO full write policy**
- Consequence: Behavior of WDATA writes when FIFO at 32 bytes is excluded from scope; verification must call out this case rather than specify policy. Dependent behavior: REQ:TX_FIFO verification directed tests must include test vectors that identify the excluded case.

**UNRESOLVED: Configuration change during active frame**
- Consequence: IF:TX_CONFIG contract states "configuration change during an active frame is unresolved"; engineering proposal defines change takes effect at next byte boundary. Dependent behavior: REQ:TX_FRAME verification must not test mid-frame configuration changes; any such test would be out of scope.

**UNRESOLVED: Baud tick timing granularity**
- Consequence: IF:BAUD contract specifies "one-bit-time tick derived from baud generator"; engineering proposal chooses edge-triggered advance. Dependent behavior: serializer state machine must advance exactly one bit per tick; multi-tick scenarios excluded and must be called out.

**UNRESOLVED: TX enable default state**
- Consequence: IF:TX_CONFIG inputs include TX enable; engineering proposal defines default state. Dependent behavior: reset behavior of Block:TX_FIFO and Block:TX_SERIALIZER must be consistent with default enable state; affects REQ:TX_DISABLE initial conditions.

**UNRESOLVED: Watermark configuration value**
- Consequence: REQ:TX_STATUS references "configured TX watermark"; engineering proposal defines watermark threshold but not configuration mechanism. Dependent behavior: tx_watermark level output must reflect FIFO depth below configured threshold; verification must test at multiple threshold values.

**UNRESOLVED: Reset polarity and reset behavior of FIFO/status**
- Consequence: SDS excludes "TL-UL register transport and decode, 16x baud NCO implementation, UART receiver, Pin override, SoC integration and clock/reset generation"; engineering proposal must define reset behavior within these exclusions. Dependent behavior: REQ:TX_DONE and REQ:TX_STATUS reset values must be specified; affects initial tx_empty and tx_watermark levels.

## 6. Verification obligations: each requirement should have stimuli, expected observations, and negative tests

**REQ:TX_FRAME verification**:
- Stimuli: generate test bytes (0x00, 0xFF, 0x55, 0xAA); apply IF:BAUD tick stream
- Expected observations: pin sequence matches bit-accurate golden frame oracle: start 0, eight data LSB first, parity bit if enabled, stop 1; idle high between frames
- Negative tests: verify idle state is 1; verify start bit is 0; verify data bits are LSB first (bit 0 first); verify stop bit is 1; verify parity position between data and stop when enabled

**REQ:TX_PARITY verification**:
- Stimuli: transmit representative bytes (0x00-0xFF) with parity disabled, then enabled with odd selection, then enabled with even selection
- Expected observations: parity disabled: no parity bit in frame; odd parity: parity bit makes total odd number of 1s; even parity: parity bit makes total even number of 1s; parity bit position between last data bit and stop bit
- Negative tests: verify no parity bit when parity disabled; verify correct parity calculation for all 256 byte values; verify parity bit not counted in data bit order

**REQ:TX_FIFO verification**:
- Stimuli: directed FIFO tests: enqueue sequence of bytes; write at capacity boundary; sequential transmission
- Expected observations: FIFO enqueues bytes in write order; 32-byte capacity; sequential byte transmission matches enqueue order; tx_empty asserts when FIFO empty; tx_watermark asserts when FIFO depth below threshold
- Negative tests: verify writes when FIFO at 32 bytes are excluded (not specified); verify no serial frames emitted when FIFO empty; verify tx_watermark level changes at threshold; verify FIFO order preserved across TX disable/re-enable

**REQ:TX_DISABLE verification**:
- Stimuli: disable TX; enqueue multiple bytes; re-enable TX
- Expected observations: no serial frames transmitted while TX disabled; upon re-enable, bytes transmitted in FIFO order; tx_empty and tx_watermark reflect FIFO state during disabled period
- Negative tests: verify no frames emitted during disable period; verify tx_done not asserted during disable; verify FIFO level unchanged during disable

**REQ:TX_DONE verification**:
- Stimuli: queue one byte; queue two bytes; transmit until FIFO empty
- Expected observations: tx_done asserted only after final byte's final stop-bit completes; tx_done cannot precede stop-bit completion; tx_empty asserts when FIFO empty but may differ from tx_done timing; one-byte queue: tx_done after that byte's stop; two-byte queue: tx_done after second byte's stop, first byte's tx_empty may assert earlier
- Negative tests: verify tx_done not asserted mid-frame; verify tx_done not asserted when FIFO not empty; differentiate tx_done from tx_empty in timing and condition

**REQ:TX_STATUS verification**:
- Stimuli: vary FIFO depth (empty, below watermark, at watermark, above watermark, full); transmit bytes and observe status
- Expected observations: tx_empty persists while FIFO empty, independently of tx_done; tx_watermark level reflects FIFO depth below configured threshold; levels update as bytes transmit; tx_done pulse after final frame completion
- Negative tests: verify tx_empty does not de-assert prematurely when bytes in serializer; verify tx_watermark does not assert above threshold; verify tx_done does not assert when FIFO has remaining bytes; verify status independence: tx_done pulse does not clear tx_empty level

**Baud pacing verification**:
- Stimuli: transmit at multiple baud rates; verify frame timing scales with baud tick period
- Expected observations: frame duration inversely proportional to baud rate; bit timing accurate across baud rates; serializer state machine advances one bit per tick regardless of tick frequency
- Negative tests: verify no frame corruption at high baud rates; verify serializer does not advance multiple bits per tick; verify idle state maintained between frames at all baud rates