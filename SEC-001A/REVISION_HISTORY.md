# SEC-001A — Revision 1 research draft

2026-12-05. Research only; no implementation authority or engineering acceptance. All limits remain to be bound by authorized sources.

## Traceability
- Original proposed taxonomy D01–D24: numbering retained without renumbering or deletion.
- SEC-001 revision 0 added **D25 Firmware and hardware-software interface contracts**: registers, memory map ownership, interrupts, ROM/firmware ABI and boot handoff.
- SEC-001 revision 0 added **D26 Silicon bring-up, characterization and post-silicon observability**: trace/monitors, debug access, characterization hooks and downstream validation handoff.
- D25/D26 affect pre-silicon definition; post-GDS execution is not automatically included in commercial scope.
- Revision 1 retains all 26 parent IDs and original primary classifications, adds 104 two-level leaves, refines applicability and evidence. Original 82 obligation IDs and 51 dependency IDs are preserved in revision0, not replaced or asserted equivalent to the new coverage leaves. Leaves are coverage categories, not obligation IDs.
- Four approved scenario pilots P01–P04 replace exhaustive contract elaboration. P02/P04 restricted to one end-to-end thread each.
- No third level, no all-to-all dependency graph, no universal contract schema, no Core gap audit. No code or approval changes.
