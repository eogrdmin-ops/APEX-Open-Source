# Security model: private review transport (prototype)

This module is an offline reference component for the existing APEX command center. It is not a deployed gateway, an agent scheduler, or a security certification.

## Default-deny rules
- Owner explicitly enables the gate; pause is persisted. No automatic restart or re-enabling.
- Individual random credentials, distinct identities, explicit sender/receiver allowlists, authenticated TLS transport if deployed. Never put credentials into a model prompt, a shared document, or GitHub.
- Signed envelopes, 5-minute maximum validity, persistent unique message IDs, per-sender rate limits.
- Only review requests and replies, tied to a specific artifact SHA-256. No remote shell, payment, file, email, tool execution, privilege changes or skill installation.
- A signed result proves possession of a configured key, not the identity of a model or correctness of its claims. Independent reproduction and human acceptance remain necessary. A recorded result is not marked verified.
- Treat every message and external skill as untrusted content. The module never interprets or executes text. The receiving model must have separate, narrow capabilities and an explicit human-approved task. Do not forward secrets or private records.
- For a real deployment, put credentials in an operator-controlled secret store outside model contexts, isolate processes by identity, protect the SQLite file and operator-only control path, use TLS, enforce request-size/concurrency limits before parsing, and establish key revocation/rotation, retention and incident procedures.
- The demo uses local HMAC verification; the central verifier can impersonate a sender if compromised. Independent public-key verification is preferable before multi-operator deployment.
- The owner must be able to stop every scheduler and connection without agent approval. Do not create public tunnels or unattended execution services.

## Acceptance gates before enabling cross-environment traffic
1. Verify the current command-center source and authentication independently; no public data plane.
2. Use synthetic messages only, test rejected unsigned/tampered/expired/duplicate/unauthorized requests and operator stop.
3. Two separately authorized clients exchange a request and response with matching message IDs and evidence; neither can review itself.
4. An independent reviewer reproduces the claimed finding; the owner approves any real-world action.
5. Start with bounded on-demand tests; no unattended API polling or recurring execution until the owner confirms a cost limit, host, credentials, and stop path.

`python -m unittest test_review_gate -v` runs the reference tests. Passing tests does not prove deployment security or that external AI clients are connected.
