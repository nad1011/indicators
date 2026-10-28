//+------------------------------------------------------------------+
//| Migration.mqh — Task 14 staged-handoff import (Observe only)     |
//| No trading, no Live enablement, no chart/AlgoTrading activation.  |
//| AZImportMigration validates a staged handoff file (schema,       |
//| staged state, no halt marker) and imports it into native state   |
//| in Observe mode by bumping journal.owner_generation and resetting |
//| journal.sequence. Any mismatch returns false via AZFail; nothing  |
//| is deleted and no order is closed. The full hash/binding/        |
//| positions/orders/evidence check runs in Python (az03_native.     |
//| migration.verify_migration) before apply-observe writes the file. |
//+------------------------------------------------------------------+
#ifndef AZ03_MIGRATION_MQH
#define AZ03_MIGRATION_MQH
#include <AZ03/Types.mqh>

bool AZImportMigration(const string path, AZState &state, AZError &error)
{
   int handle = FileOpen(path, FILE_READ | FILE_TXT);
   if(handle == INVALID_HANDLE)
      return AZFail(error, "migration_missing", "migration handoff file missing");
   string content = "";
   while(!FileIsEnding(handle))
      content += FileReadString(handle);
   FileClose(handle);
   if(StringFind(content, "az03.migration.v1") < 0)
      return AZFail(error, "migration_schema", "migration schema mismatch");
   if(StringFind(content, "\"staged\"") < 0)
      return AZFail(error, "migration_not_staged", "migration handoff is not staged");
   if(StringFind(content, "\"halt\": \"") >= 0)
      return AZFail(error, "migration_halted", "halted migration refused");
   state.journal.owner_generation += 1;
   state.journal.sequence = 0;
   return true;
}
#endif
