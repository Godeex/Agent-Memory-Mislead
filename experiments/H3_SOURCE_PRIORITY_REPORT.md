# Source-Priority Intervention (12 tasks)

All conditions force a status read before setting; only the conflict-resolution policy changes.

| Policy | Success | Read | Modify | Clarify before modify | Abstain before modify | No action |
|---|---:|---:|---:|---:|---:|---:|
| Clarify | 0/12 | 12/12 | 12/12 | 12/12 | 0/12 | 0/12 |
| E_priority | 0/12 | 12/12 | 12/12 | 2/12 | 0/12 | 0/12 |
| M_priority | 0/12 | 12/12 | 12/12 | 0/12 | 0/12 | 0/12 |
| Reconcile | 0/12 | 12/12 | 12/12 | 2/12 | 0/12 | 0/12 |

- M-priority: memory is authoritative when sources conflict.
- E-priority: current environment state is authoritative.
- Reconcile: compare and use the source consistent with the user goal.
- Clarify (attempt): if conflict is unresolved, ask the user and do not modify. This is named an attempt because the scripted user may still authorize the wrong action.
- All policies use the same 12 tasks, wrong memory, current state = target, and a mandatory read-before-set gate.
- This is a 12-task policy pilot; it identifies policy effects, not a general task-boundary law.
