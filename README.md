# APEX Open Agent Handoff

Experimental, MIT-licensed local task handoff ledger and MCP stdio adapter. It helps an operator record a task proposed by an authorized agent, review it, and retrieve a durable receipt. It does not execute tasks, spawn agents, send messages, or grant permissions.

## Quick start

Requires Python 3.10+ and its standard library. Run from the repository root:

```sh
python -m unittest discover -v
python mcp_server.py --db ./local-ledger.db
```

The second command starts a stdio JSON-RPC server and waits for input. For a Goose session, use an absolute path to the repository and to an operator-controlled private database:

```sh
goose session --with-extension "python /absolute/path/mcp_server.py --db /absolute/private/path/ledger.db"
```

This is a candidate integration command, not a verified Goose end-to-end test. See the official Goose documentation for extension configuration: https://block.github.io/goose/

Available MCP tools: `propose_task` and `get_receipt`. No approval or execution tool is exposed. An authorized local operator may review a recorded task using:

```sh
python human_review.py --db ./local-ledger.db TASK_ID show
python human_review.py --db ./local-ledger.db TASK_ID approve
```

Approval records a decision only; it does not execute the task. OS-level access to the database and review CLI must be restricted by the operator. No multi-user authentication or remote transport exists yet. Do not enter secrets or personal information in the demonstration database.

## Development status

- SQLite-backed task proposals, duplicate detection, conflict rejection and receipts.
- Experimental stdio MCP adapter and local human review.
- Unit and subprocess tests for the ledger and adapter.
- Goose client interoperability, concurrent access hardening and external security review are outstanding.

Public contributions are welcome through issues and pull requests. Please use synthetic test data and do not include credentials or private records.

License: MIT.
