# Final audit -- blood-harness P0/P1

Audit date: 2026-07-01 (local workspace).

## Acceptance evidence

| Check | Observed |
|---|---|
| `blood-0.0.25 check` | `ok: check` (run twice after final edits) |
| `blood-0.0.25 lint` | `ok: 0 lint findings` (run twice) |
| `blood-0.0.25 test` | `passed=16 failed=0` (run twice) |
| `blood-0.0.25 build` | `ok: built blood_harness.main -> blood_harness` (binary gitignored) |
| `python3 scripts/smoke_fake_model.py` | `PASS fake model smoke: 28 journal events, 8 meters, 4 edits` (run twice) |
| MCP server/client | `server/discover`, `tools/list`, `tools/call` ok; `mcp-client call bash` with `timeout_ms:100` returned `exit_code: 124`, `timed_out: true`, partial output saved |
| Real model smoke (farm-16k `deepseek-v4.1-flash-free`) | simple reply `pong` produced meter with cached tokens; transcript-edit prompt produced 4 `transcript_edit` events and 12 meter lines; UI page contained `[harness] turn` and `adopted model transcript edit` |

## Scope and contracts

- Prompt conditionality covered by O0 unit tests e2e fake smoke: no `skill` word when no visible skill, manual-only omitted from catalog, `/skill:name` expands full body, unknown skill HTTP 400 without model call.
- `transcript.json` adoption, broken JSON rollback, 4xx rollback/retry, and append-only journal verified by fake smoke and unit tests.
- Bash `timeout_s`/`timeout_ms`, process-group kill, partial-output retention, saved outputs and MCP parity verified by unit tests and local MCP smoke.
- Context sections (`AGENTS.md`, skills, named `.blood-harness/mcp.json`) appear only when present; fake smoke checks absent/present transitions.
- UI remains black/white server-rendered HTML without `<script>`; meter and transcript-edit events rendered.

## Residual risks / limits

- A model that repeatedly edits its transcript can hit the 12-step cap before a final no-tool answer (observed once with a deliberately repetitive real prompt); existing limit, not a correctness bug.
- Contract TZ NFR-02 uses "atomic text files" wording; transcript writes use direct text write and last_good rollback rather than fsync/rename atomicity. Tests cover broken/4xx rollback, not power loss.
- Smoke uses a fake OpenAI endpoint; real-model path depends on external `http` stack (pre-alpha).


## Hardening pass (task 04)

- Added persisted `error` journal events rendered after reload; final agent errors return HTTP 500 and stay visible.
- Unknown tool names and empty/malformed `bash` arguments now return an error tool result without spawning bash; `timeout_s` clamps at 86400 seconds.
- Model requests retry network, 408, 429 and 5xx up to 3 attempts with 200/400 ms backoff; POST body capped at 1 MiB.
- Added `GET /health` (`{"ok":true}`) and UI headers `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- Two clean runs: check ok, lint 0 findings, 18 tests passed, build ok, fake smoke PASS (39 events, 11 meters, 4 edits, 1 error).


## Sessions and UI pass (task 05)

- Added left sidebar listing `main` and named sessions with first-message titles and turn counts; `+ Новый чат` creates isolated `<session-dir>/sessions/<id>/` state; switching and reset use native links/forms.
- Routes: `GET/POST /s/<id>`, `POST /new`, `POST /s/<id>/reset`; invalid/missing ids return 404 and are validated against `[A-Za-z0-9_-]{1,64}`.
- Redesigned responsive black/white CSS with system font, sticky composer, scroll anchor, focus states, dark mode; still no `<script>`.
- Two clean runs: check ok, 0 lint findings, 19 tests passed, build ok, fake smoke PASS with session switch ok.


## Dev auto-reload

- `bloodharness` now supervises the serve process: watches `main.blood`, `package.blood` and `package.lock`; on change it rebuilds with `blood-0.0.25 build` and restarts the server on the same port.
- Verified by touching `main.blood` while the server ran: two URL announcements, rebuild succeeded, `/health` worked before and after. `BLOODHARNESS_NO_RELOAD=1` disables the watcher.


## UI redesign pass

- Reworked the black/white server-rendered UI: 272px sidebar with brand mark, ghost new-chat button, active session card, counts and footer; sticky topbar; conversational bubbles with assistant avatar and markdown rendering (headings, lists, inline code, fenced code blocks); compact meter/transcript notes; centered empty state; mobile horizontal session strip; native textarea growth via `field-sizing: content` where supported.
- All content escaped; fenced code and inline code remain plain escaped HTML inside `<pre>/<code>`, no scripts.
- Added markdown unit test (20 tests total); check ok, 0 lint findings, build ok, fake smoke PASS.


## Caret/placeholder polish

- Removed `-webkit-font-smoothing:antialiased` and `text-rendering:optimizeLegibility` to keep text crisp on non-Retina displays.
- Hid the caret while the textarea shows its placeholder (`:placeholder-shown`), so the white caret no longer collides with «На…» visually; reduced focus ring from 3px to 1px.
