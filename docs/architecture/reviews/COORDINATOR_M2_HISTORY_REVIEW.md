# Coordinator M2 history review — 2026-11-11

Relocation gate independently verified: the old C:/Users/SKV/Desktop/private_agent is now a junction to D:/Projects/private_agent. The two paths identify the same directory. Earlier separate-copy and waiting-finalizer notes are historical. The disabled old cutover guard should remain; do not repeat migration or delete through either alias.

Focused verification: worker test_subagent_history.py: 11 passed in 0.44s, with a process-wide AsyncMock provider guard. test_subagent_history_ui.test.cjs equivalent actual command: `node --test --test-reporter=spec tests/subagent-history-ui.test.cjs`: 8 passed in 333.1251ms. No full regressions, cloud inference or manual browser verification. Existing async tests spawn tasks inside short-lived mock contexts; their child tasks can outlive the mock. Keep offline guarding alive through cancellation/collection in the fixture.

## Confirmed P1 blockers

1. `_load_history` filters malformed entries and merges duplicates into a dictionary; `_persist` serializes only that dictionary. Temporary input contained one normal record, one no-ID object, one string, and two same-ID records with conflicting note fields. After save, 5 records became 2, the malformed entries and first conflicting duplicate value were absent, and no backup existed. Read-only projection can be normalized, but persistence must preserve original cold records or retain a complete verified backup before any transformation. Current tests assert only surviving IDs and one merged field, so they do not detect this loss.
2. `_persist` catches backup errors then overwrites the original. Temporary corrupt input plus patched shutil.copy2 raising OSError reproduced original_preserved=False and backup_exists=False. Fail closed when a required backup cannot be made. An older .corrupted file also must not substitute for backing up a different current original. Test both cases.

## Next bounded worker task

Gemini retains subagents.py/history-test/report ownership. Add genuine RED cases for malformed/raw cold record preservation, duplicate conflicts, backup-copy failure and pre-existing unrelated backup. Fix only history projection/persistence with no provider, runtime, permission or UI changes. Repair async test fixture lifetime so no spawned model task escapes its mock, cancel and collect temporary tasks before restoring globals. Run targeted tests; report actual RED/GREEN. Do not mark M2 complete.

Graph list_projects and check_index_coverage were attempted; both returned Transport closed. Review used exact source and synthetic temporary-state probes. No exhaustive impact/security certification. Durable RunStore child execution and real-browser history rendering remain separate outstanding checks.
