# blood-harness artifact contracts

## transcript.json

- JSON object: `{"messages": [ ... ]}` where each item is an OpenAI chat message object with a non-empty `role`.
- The system prompt is assembled by the harness and is not stored in the transcript.
- The model may edit the file with `bash`; the harness adopts a changed valid file before the next request.
- `transcript.last_good.json` holds the last accepted transcript and is used for rollback.
- Broken JSON or a message without `role` is rejected, restored from `last_good`, and followed by a `[harness]` note to the model.
- An HTTP 4xx rejection of an adopted edit restores `last_good` plus a `[harness]` note and retries once.

## Meter line

- Format: `[harness] turn N | context X tok | in A / out B | elapsed Tms` (optional `/ cached C` when cached tokens exist).
- `context` = API prompt+completion tokens, or transcript and prompt byte length / 4 when usage is absent.
- Appended after every model turn to the transcript as a user message and to `session.jsonl` as a `meter` event.

## Session journal events

- Every event has `kind`, `text`, `reasoning`, `tool_calls`, `tool_call_id`, `command`, `exit_code`.
- Kinds: `user`, `assistant`, `tool`, `meter`, `transcript_edit`, `error`.
- Assistant events also carry `prompt_tokens`, `completion_tokens`, `cached_tokens`, `elapsed_ms`.
- Tool events also carry `elapsed_ms`, `output_path`.

## Bash output

- `BashOutput`: exit code, timed_out flag, combined output, elapsed_ms, output_path.
- Timeout exit code is 124; partial output is kept and saved; full output path is `<session-dir>/log/outputs/`.
- `timeout_s` in the tool schema overrides the default `BLOOD_HARNESS_BASH_TIMEOUT_MS` and is clamped to 86400 seconds.
- Unknown tool names and empty/malformed bash arguments return an error tool result and do not spawn bash.

## Web endpoints and resilience

- `GET /health` returns `200` with JSON `{"ok":true}`.
- HTML responses include `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.
- Model requests retry network errors and HTTP 408/429/5xx up to three attempts total with short backoff; a final agent error is appended to the journal as an `error` event and rendered in the UI.
- Web POST bodies over 1 MiB return 413.

## Prompt sections

- Core always contains the editable context path and the no-tool-call finish rule.
- `<skills>` appears only when at least one default-visible skill exists and contains `name: description — path`.
- `<project_instructions>` appears only when `AGENTS.md` exists; `<mcp_servers>` only when the named config lists servers.
- If no default-visible skill exists and project instructions/MCP do not mention skills, the prompt contains no word `skill`.


## Sessions and UI

- Default session id `default` uses `BLOOD_HARNESS_SESSION` and its parent directory for transcript, last_good and outputs.
- Named session ids match `[A-Za-z0-9_-]{1,64}` and live at `<base-dir>/sessions/<id>/session.jsonl`; transcript, last_good and `log/outputs/` are siblings in that session directory.
- Routes: `GET /`, `GET /s/<id>`, `POST /`, `POST /s/<id>`, `POST /new`, `POST /reset`, `POST /s/<id>/reset`, `GET /health`.
- The sidebar lists `default` plus existing named sessions with the first user message as title and user-message count; active session is highlighted. HTML stays server-rendered without `<script>` and keeps black/white styling with system fonts and sticky composer.
- Invalid/unknown session ids return 404 and cannot escape `<base-dir>/sessions/`.
