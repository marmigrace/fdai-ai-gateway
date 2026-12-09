# Quality gates
Test every policy branch with mock backends, especially authorization, quotas, safety refusal, transient failover and redaction. Never use live model credentials in CI.