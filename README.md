# blood-harness

Ultra-minimal coding-agent harness written in [Blood](https://github.com/anomalyco/blood) (`0.0.25`).

- **One tool:** `bash`.
- **Black/white web UI:** server-rendered HTML + plain CSS, no JavaScript frameworks.
- **JSONL sessions:** the entire conversation/tool history is one append-only `.jsonl` file.
- **Skills:** `skills/<name>/SKILL.md` directories; read on demand with `bash`.
- **MCP:** MCP stdio server exposing `bash`; tiny MCP stdio client for external servers.
- **Ultra-minimal prompt:** model is told only about `bash` and `skills/<name>/SKILL.md`.

Blood is pre-alpha; its crypto/TLS stack is unaudited. Do not expose this server to untrusted networks.

## Build

Requires `blood-0.0.25`:

```sh
blood-0.0.25 pkg lock
blood-0.0.25 check
blood-0.0.25 test
blood-0.0.25 build        # -> ./blood_harness
```

## Web UI

```sh
export BLOOD_HARNESS_BASE_URL=http://127.0.0.1:16000/v1
export BLOOD_HARNESS_API_KEY=...
export BLOOD_HARNESS_MODEL=deepseek-v4.1-flash-free

./blood_harness serve
# open http://127.0.0.1:8787/
```

The page posts a message, appends the user event, runs the model loop (model call → optional `bash` tool call(s) → repeat, max 12 steps), appends assistant/tool events to the JSONL log, and redirects back. **new** resets the session file.

### Environment

| Variable | Default | Meaning |
|---|---|---|
| `BLOOD_HARNESS_BASE_URL` | `$OPENAI_BASE_URL` or `https://api.openai.com/v1` | OpenAI-compatible base URL |
| `BLOOD_HARNESS_API_KEY` | `$OPENAI_API_KEY` or empty | Bearer token |
| `BLOOD_HARNESS_MODEL` | `gpt-4o-mini` | Model id |
| `BLOOD_HARNESS_SESSION` | `.blood-harness/session.jsonl` | JSONL session path |
| `BLOOD_HARNESS_CWD` | current process cwd | `bash` working directory |
| `BLOOD_HARNESS_PORT` | `8787` | Web UI port |
| `BLOOD_HARNESS_BASH_TIMEOUT_MS` | `30000` | Default `bash` timeout |

### JSONL event shape

One JSON object per line:

```json
{"kind":"user","text":"...","reasoning":"","tool_calls":[],"tool_call_id":"","command":"","exit_code":0}
{"kind":"assistant","text":"...","reasoning":"...","tool_calls":[{"id":"...","name":"bash","arguments":"{\"command\":\"...\"}"}],"tool_call_id":"","command":"","exit_code":0}
{"kind":"tool","text":"exit_code: 0\ntimed_out: false\nstdout:\n...\nstderr:\n","reasoning":"","tool_calls":[],"tool_call_id":"...","command":"...","exit_code":0}
```

The model request is rebuilt from this file on every step; only `system`, user/assistant/tool messages are sent. `reasoning` is preserved as `reasoning_content` for models that use it.

## MCP

### Server (exposes `bash`)

```sh
./blood_harness mcp
```

Newline-delimited JSON-RPC 2.0 over stdio using `mcp.stdio` / `mcp` / `jsonrpc`. It targets protocol `2026-07-28` (handshake-free `server/discover`, `tools/list`, `tools/call`) and also negotiates `2025-11-25` / `2025-06-18` for legacy `initialize` clients.

Example (modern protocol):

```sh
printf '%s\n' \
'{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
'{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
'{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"bash","arguments":{"command":"echo hi"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' \
| ./blood_harness mcp
```

### Client (for external MCP stdio servers)

```sh
./blood_harness mcp-client list <program> [args...]
./blood_harness mcp-client call <tool> <json-args> <program> [args...]
```

Example:

```sh
./blood_harness mcp-client list ./blood_harness mcp
./blood_harness mcp-client call bash '{"command":"echo client-ok"}' ./blood_harness mcp
```

The client performs `initialize` → `notifications/initialized` → `tools/list` or `tools/call` and prints the raw JSON `result` (or an error on stderr, exit 1).

## Skills

```sh
./blood_harness skills          # list skills/<name>/SKILL.md
./blood_harness help
```

The prompt tells the model:

> Skills live in `./skills/<name>/SKILL.md`; read one with `bash` when it matches the task.

See [`skills/README.md`](skills/README.md). The canonical Blood syntax skill is vendored at [`skills/blood/`](skills/blood/) and follows [`anomalyco/blood` `skills/blood`](https://github.com/anomalyco/blood/tree/dev/skills/blood).

## Layout

- `main.blood` — everything: config, model call (OpenAI-compatible chat/completions over `http`), `bash` tool, web UI, MCP server/client, skills discovery, tests.
- `package.blood` / `package.lock` — deps: `mcp.stdio`, `http` (+ `html`, `schedule`, `tls`, `tls.io`); `skills/**` is unloaded so upstream Blood example files are never compiled into the package.
- `skills/` — skills directory (`skills/blood` vendored from upstream).
- `.blood-harness/session.jsonl` — default runtime state (not committed).

## Limits (intentional, P0/P1)

- One tool only: `bash`. No edit/read tool.
- No streaming; one synchronous `bash` call per tool call, output truncated (64 KiB stdout / 16 KiB stderr).
- Timeout uses `Process.run_status`; a timed-out command is reported as `exit_code: 124`, `timed_out: true` (intermediate output is discarded on timeout).
- Max 12 agent steps per web request.
- No auth on the web UI; bind to localhost only (listen port only).
- Not production-ready: Blood `0.0.25` is pre-alpha.
