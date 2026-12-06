# Pending founder decisions — no new authority granted

| ID | Proposal | Alternative / tradeoff | Status |
|---|---|---|---|
| MD01 | Logical three-plane stores and common atomic serialization boundary; defer physical layout | Separate services may complicate atomicity | PENDING |
| MD02 | Historical compatibility lane, immutable import, zero automatic authority | In-place upgrade risks laundering approvals | PENDING |
| MD03 | Mandatory CP01 before dependent work; production dispatch/release disabled | Big-bang migration loses isolation | PENDING |
| MD04 | Keep old tests unchanged; separately approved target-port deltas | Rewriting old assertions destroys historical baseline | PENDING |
| MD05 | Preserve core pure evaluators, reconcile abstract flows and typed rules | Replacing all evaluators increases regression risk | PENDING |
| MD06 | Default conservative whole-snapshot fencing until W05 validated | Early selective reuse risks stale output | PENDING |
| MD07 | Explicit qualification and realization records, never promote legacy binding | Legacy shortcut is incompatible with CA04/10 | PENDING |
| MD08 | Independent exact-manifest release after all composition/assurance gates | Child status rollup violates CA12 | PENDING |

Approval of this blueprint is not implementation authorization. SEC-005 and SEC-006 require separate authorization. No changes to enacted CA or MP decisions proposed.

