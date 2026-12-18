# Security model
- Runs only on your PC, in your session. No server, no telemetry.
- Your API key is stored in `%USERPROFILE%\.opendesk-agent.json` and sent
  only to the endpoint you configured. Screenshots go to that same model.
- Dry-run and per-batch approval are ON by default.
- The agent is instructed to never type passwords or verification codes,
  and to stop and ask instead. Typed text is never written to logs.
- Stop button halts the loop between actions. Closing the window ends it.
- Only run tasks you would do yourself; supervise sends/publishes/deletes.
