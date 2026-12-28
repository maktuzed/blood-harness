# blood-harness

Ultra-minimal coding-agent harness written in [Blood](https://github.com/anomalyco/blood) (`0.0.25`).

- **One tool:** `bash`.
- **Black/white web UI:** server-rendered HTML + plain CSS, no JavaScript frameworks.
- **Append-only journal:** `.blood-harness/session.jsonl` holds UI history (`user`, `assistant`, `tool`, `meter`, `transcript_edit`).
- **Model-editable context:** `.blood-harness/transcript.json` is written by the harness and can be edited by the model with `bash`; a changed valid version is sent next, broken JSON or an API-rejected edit rolls back to `transcript.last_good.json` with a `[harness]` note.
- **Conditional prompt:** a minimal core plus optional sections that appear only when present: project `AGENTS.md`, default-visible skills catalog, named MCP servers, environment. With no visible skills the prompt contains no word `skill`.
- **Skills:** `skills/<name>/SKILL.md` frontmatter (`name`, `description`, `disable-model-invocation`); default skills show only as name, description and path; `/skill:name ...` expands the full skill text into the user message.
- **Meter:** after every turn `[harness] turn N | context X tok | in ... / out ... | elapsed ...ms` is appended to the transcript and journal and rendered in the UI.
- **MCP:** MCP stdio server exposing `bash`; tiny MCP stdio client for external servers; `.blood-harness/mcp.json` lists named servers for the prompt note.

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

The page posts a message, appends the user event, runs the model loop (model call → optional `bash` tool call(s) → repeat, max 12 steps), appends assistant/tool/meter/transcript-edit events to the JSONL journal, and redirects back. **new** clears the journal and transcript state. The UI renders meter lines, transcript-edit notes, and tool blocks in black and white without JavaScript.

Each turn syncs `transcript.json` with the model's version and saves `transcript.last_good.json` after an accepted turn. `AGENTS.md` (in `BLOOD_HARNESS_CWD` or current cwd), the skills catalog, and `.blood-harness/mcp.json` are added to the first request only when present.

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
| `BLOOD_HARNESS_SKILLS` | `skills` | Skills directory |

### JSONL event shape

One JSON object per line in the append-only journal:

```json
{"kind":"user","text":"...","reasoning":"","tool_calls":[],"tool_call_id":"","command":"","exit_code":0}
{"kind":"assistant","text":"...","reasoning":"...","tool_calls":[{"id":"...","name":"bash","arguments":"{\"command\":\"...\"}"}],"tool_call_id":"","command":"","exit_code":0,"prompt_tokens":30,"completion_tokens":7,"cached_tokens":0,"elapsed_ms":12}
{"kind":"tool","text":"exit_code: 0\ntimed_out: false\nelapsed_ms: 4\noutput_path: .blood-harness/log/outputs/t1_c0.txt\noutput:\n...","reasoning":"","tool_calls":[],"tool_call_id":"...","command":"...","exit_code":0,"elapsed_ms":4,"output_path":".blood-harness/log/outputs/t1_c0.txt"}
{"kind":"meter","text":"[harness] turn 1 | context 37 tok | in 30 / out 7 | elapsed 25ms","reasoning":"","tool_calls":[],"tool_call_id":"","command":"","exit_code":0}
{"kind":"transcript_edit","text":"adopted model transcript edit (3 messages)","reasoning":"","tool_calls":[],"tool_call_id":"","command":"","exit_code":0}
```

Model requests are built from `transcript.json` (`{"messages":[ ... ]}`) plus the dynamic system prompt, not from the journal. The journal is append-only UI history and usage totals. `reasoning` is preserved as `reasoning_content` for models that use it.

### Transcript editing and rollback

- The model can edit `.blood-harness/transcript.json` with `bash`; the harness adopts a changed valid file and appends the tool results and meter note to it.
- Broken JSON or a message without `role` restores the previous transcript and adds a `[harness]` note to the model.
- A valid edit rejected by the API with 4xx restores `transcript.last_good.json`, adds a note and retries once.
- Full bash output is saved under `.blood-harness/log/outputs/`; the model sees a capped excerpt with exit code, elapsed time and output path.

### Prompt, skills and context

The core prompt names `bash`, the editable transcript path, the meter line and the no-tool-call finish rule. Optional sections:

- `<project_instructions>` — `AGENTS.md` if present, capped at 40000 bytes.
- `<skills>` — only default-visible skills, each as `name: description — path`; skills with `disable-model-invocation: true` are omitted. A request starting with `/skill:name ...` injects `<skill name=... location=...>full body</skill>` plus the remaining text.
- `<mcp_servers>` — named servers from `.blood-harness/mcp.json` with `blood-harness mcp-client` commands.
- `<environment>` — cwd and model.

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

Default-visible skills appear in the prompt as `name: description — path`; the model reads `SKILL.md` with `bash` when needed. Add `disable-model-invocation: true` to the frontmatter to hide a skill from the catalog; send `/skill:name ...` to inject its full body into the request.

### MCP named config

Optional `.blood-harness/mcp.json`:

```json
{
  "servers": {
    "fs": {"command": "npx", "args": ["-y", "@modelcontextprotocol/server-filesystem", "."]}
  }
}
```

The prompt lists each server name and the `blood-harness mcp-client list|call` command; MCP tools remain reachable through `bash`.

See [`skills/README.md`](skills/README.md). The canonical Blood syntax skill is vendored at [`skills/blood/`](skills/blood/) and follows [`anomalyco/blood` `skills/blood`](https://github.com/anomalyco/blood/tree/dev/skills/blood).

## Layout

- `main.blood` — everything: config, model call (OpenAI-compatible chat/completions over `http`), `bash` tool, web UI, MCP server/client, skills discovery, tests.
- `package.blood` / `package.lock` — deps: `mcp.stdio`, `http` (+ `html`, `schedule`, `tls`, `tls.io`); `skills/**` is unloaded so upstream Blood example files are never compiled into the package.
- `skills/` — skills directory (`skills/blood` vendored from upstream).
- `.blood-harness/session.jsonl` — append-only UI journal (not committed).
- `.blood-harness/transcript.json` / `transcript.last_good.json` — model-editable context and rollback copy (not committed).
- `.blood-harness/log/outputs/` — full bash outputs (not committed).
- `.blood-harness/mcp.json` — optional named MCP server config.
- `scripts/smoke_fake_model.py` — fake OpenAI smoke for transcript edits, rollback, meter and UI events.

## Limits (intentional, P0/P1)

- One tool only: `bash`. No edit/read tool.
- No streaming; one synchronous `bash` call per tool call, combined output truncated to 64 KiB in the model excerpt; full output saved to `.blood-harness/log/outputs/`.
- Timeout (`timeout_s` in the tool arguments or `BLOOD_HARNESS_BASH_TIMEOUT_MS` default) kills the process group; partial output is kept and saved; timed-out commands report `exit_code: 124`, `timed_out: true`.
- Max 12 agent steps per web request.
- No auth on the web UI; bind to localhost only (listen port only).
- Not production-ready: Blood `0.0.25` is pre-alpha.
