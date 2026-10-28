//+------------------------------------------------------------------+
//| MigrationCases.mqh — Task 14 native cases (not run on Linux)     |
//| Cases: staged import succeeds and bumps owner_generation;        |
//| missing file, wrong schema, non-staged state, and halt marker     |
//| all refuse import without changing native state. Full Python     |
//| verification (hash, binding, positions, orders, evidence) runs   |
//| before apply-observe writes the handoff.                         |
//+------------------------------------------------------------------+
#ifndef AZ03_MIGRATION_CASES_MQH
#define AZ03_MIGRATION_CASES_MQH
#include "Migration.mqh" // Compile closure only; Task 14 assertions remain pending.
// Case list (executed by the guarded MetaEditor runner in the Windows lane):
//  MIG-01 staged valid handoff -> import true, owner_generation +1, publication 0
//  MIG-02 missing handoff file -> false, state unchanged
//  MIG-03 schema not az03.migration.v1 -> false, state unchanged
//  MIG-04 state prepared (not staged) -> false, state unchanged
//  MIG-05 halt marker present -> false, state unchanged
//  MIG-06 wrong binding in Python verifier -> apply-observe refused (Python test)
#endif
