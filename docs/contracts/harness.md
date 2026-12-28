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
- Kinds: `user`, `assistant`, `tool`, `meter`, `transcript_edit`.
- Assistant events also carry `prompt_tokens`, `completion_tokens`, `cached_tokens`, `elapsed_ms`.
- Tool events also carry `elapsed_ms`, `output_path`.

## Bash output

- `BashOutput`: exit code, timed_out flag, combined output, elapsed_ms, output_path.
- Timeout exit code is 124; partial output is kept and saved; full output path is `<session-dir>/log/outputs/`.
- `timeout_s` in the tool schema overrides the default `BLOOD_HARNESS_BASH_TIMEOUT_MS`.

## Prompt sections

- Core always contains the editable context path and the no-tool-call finish rule.
- `<skills>` appears only when at least one default-visible skill exists and contains `name: description — path`.
- `<project_instructions>` appears only when `AGENTS.md` exists; `<mcp_servers>` only when the named config lists servers.
- If no default-visible skill exists and project instructions/MCP do not mention skills, the prompt contains no word `skill`.
