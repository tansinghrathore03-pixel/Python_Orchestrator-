# Architecture

## Components

- `SessionManager.Core`: WTS P/Invoke, session discovery, credential storage, RDP abstraction, state controller, diagnostics.
- `SessionManager.Service`: Windows Worker Service, automatic startup/recovery, reconciliation.
- `SessionManager.Setup`: WSM CLI, credential setup, service installation, status and diagnostics.
- `SessionManager.SessionAgent`: interactive desktop reporter for the automation session.

## Session creation

1. Enumerate WTS sessions.
2. Match only the configured automation account.
3. Reuse an eligible active/disconnected session.
4. If none is eligible, validate the loopback RDP endpoint and launch `mstsc.exe`.
5. Credentials are selected through Windows Credential Manager for `TERMSRV/127.0.0.2`.
6. Poll WTS until the account session becomes active.
7. Report Active only after account and session state verification.

`CreateProcessAsUser` is intentionally not used to create an interactive logon. The initial interactive session is established by Windows RDS through RDP.

## Security boundaries

- No password appears in JSON or process arguments.
- `mstsc.exe` receives only `/v:127.0.0.2:3389`.
- Credentials use Windows Credential Manager.
- NLA and RDS licensing remain enabled.
- The public RDP port is not changed.
- No lock bypass or mouse-jiggling behavior is implemented.
