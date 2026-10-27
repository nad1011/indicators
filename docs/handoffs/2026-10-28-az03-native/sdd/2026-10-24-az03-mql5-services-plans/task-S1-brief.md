### Task S1: Native service transport, local provisioning and test isolation

**Files:** Transport.mqh, Credentials.mqh, FakeTransport.mqh, ServiceCases.mqh,
configure script and Python contract test listed above.

**Interfaces:** `CAZCredentials::Load(string home,AZError&)`, `Reload(AZError&)`;
`CAZWebRequest : IAZHttp`; `AZServiceBindingMatches(const AZBinding&,const AZBinding&)`.
Credential getters remain private to native service components; outputs expose
only bot username/chat reference and configured status.

- [ ] Tests assert mock transport records UTF8 body bytes correctly, wrong binding refuses credentials, failed requests redact token-containing endpoint and malformed credential files do not clear old delivery cursors.

```python
assert cases["utf8_transport"]["body_hex"] == expected_utf8_hex
assert cases["wrong_binding_credentials"]["loaded"] is False
assert secret_token not in cases["http_failure"]["error"]
```
- [ ] Run Python service-contract and native `services` suites RED. Assert test fixtures cannot construct the production network transport unless explicitly selected outside harness mode.
- [ ] Implement service-only WebRequest with3second request timeout and bounded response size1MiB. Provision credentials locally with owner-only Windows ACL, no console token echo and no credential CLI argument. Existing DPAPI token requires local secure provisioning; never copy ciphertext as plaintext. Document required MT5 URL allowlist. If the installed build does not support WebRequest in service context, report that requirement blocked; do not move HTTP into the trading EA or silently add a Python dependency.
- [ ] Run mock suites and compile service with discovered build; verify token redaction and no production OrderSend dependency transitively. Do not send a real Telegram message during this step.
- [ ] Commit: `feat: add isolated native AZ03 network service transport`.

