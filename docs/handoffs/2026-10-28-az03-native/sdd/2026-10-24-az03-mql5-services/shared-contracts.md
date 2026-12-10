
Create `mt5/Services/AZ03Network.mq5` and
`mt5/Include/AZ03/Services/{Transport,Credentials,Outbox,Telegram,Calendar,ClockEvidence,Loop}.mqh`.
Native fixtures: `mt5/Tests/AZ03/{ServiceCases,FakeTransport}.mqh`.
Local helper: `scripts/configure_az03_native_services.ps1`;
`tests/test_az03_native_service_contracts.py` validates redacted wire outputs.
Service data lives only in the bound Common Files namespace from the core plan.

Transport interface: `IAZHttp::Request(string method,string endpoint,const uchar
&body[],int timeout_ms,AZHttpReply &reply,AZError &error) -> bool`.
`AZHttpReply` contains status, headers, body and measured start/end timestamps;
secret URLs remain inside transport/credentials and are never encoded in AZError.
Add service types to the central Task2 schema rather than inventing another format.

Native gate: `& .\scripts\test_az03_mql5.ps1 -Suite services -RunRoot .tmp\az03-native-tests`.
Every task uses RED/GREEN and a review, then stages only its named files, runs
`git diff --cached --check` and commits the stated message.
