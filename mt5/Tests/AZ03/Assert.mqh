#ifndef AZ03_TEST_ASSERT_MQH
#define AZ03_TEST_ASSERT_MQH
int az_assertions = 0;
int az_failures = 0;
void AZAssert(const bool condition, const string name)
{
   az_assertions++;
   if(!condition)
   {
      az_failures++;
      Print("AZ03 ASSERT FAILED: ", name);
   }
   else Print("AZ03 ASSERT PASSED: ", name);
}
#endif
