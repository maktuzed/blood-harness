# TODO -- blood-harness P0/P1

Basis: `TZ.md` (FR-01..FR-12, NFR-01..NFR-04).

Status: `[ ]` pending, `[-]` active, `[x]` done, `[!]` blocked.

## Stage P0 -- model-facing core

- [x] 01 Dynamic prompt, skills catalog and manual skill invocation -- `tasks/01-dynamic-prompt.md` -- no deps -> G1 -- `scenarios/prompt.feature`, `scenarios/skills.feature`
  Bad paths: no skills still mentions skill, manual-only skill leaks into catalog, unknown manual skill accepted (`TZ.md §3 FR-01, FR-02, FR-03, FR-04`).
- [x] 02 Self-editable transcript, rollback and meter -- `tasks/02-editable-transcript.md` -- G1 -> G2 -- `scenarios/transcript.feature`, `scenarios/meter.feature`
  Bad paths: broken JSON accepted, edited transcript overwritten, API-rejected edit not rolled back, meter skipped (`TZ.md §3 FR-05, FR-06, FR-07, FR-08`).

## Stage P1 -- bash parity and task context

- [x] 03 bash parity, task context, named MCP config and UI events -- `tasks/03-bash-context.md` -- G1,G2 -> G3 -- `scenarios/bash.feature`, `scenarios/context.feature`, `scenarios/ui.feature`
  Bad paths: timeout keeps descendants, partial output lost, optional context leaks when absent, transcript-edit/meter missing in UI (`TZ.md §3 FR-09, FR-10, FR-11, FR-12`).

## Stage P2 -- production hardening

- [x] 04 Production hardening: persisted errors, tool validation, retries and health -- `tasks/04-hardening.md` -- G1,G2,G3 -> G4 -- `scenarios/hardening.feature`
  Bad paths: unknown tool executes bash, final API error vanishes on reload, timeout_s overflows, transient 500 not retried or health/headers missing (`TZ.md §3 FR-07, FR-08, FR-09, FR-12`).

## Stage P3 -- sessions and native UI

- [x] 05 Multi-session sidebar and responsive server-rendered UI -- `tasks/05-sessions-ui.md` -- G4 -> G5 -- `scenarios/sessions.feature`
  Bad paths: session id escapes storage, unknown session opens, new session shares state with default, sidebar missing links or script added (`TZ.md §3 FR-08, §4 NFR-01, NFR-02`).
