---
id: "02"
title: "Self-editable transcript, rollback and meter"
priority: P0
status: done
depends_on: ["G1"]
gate_out: G2
tz: ["§3 FR-05, FR-06, FR-07, FR-08", "§4 NFR-01, NFR-03"]
scenarios: ["scenarios/transcript.feature", "scenarios/meter.feature"]
contracts: ["docs/contracts/harness.md"]
files: ["main.blood", "README.md", "scripts/smoke_fake_model.py"]
---

# 02 -- Self-editable transcript, rollback and meter

## Outcome

The model owns `transcript.json`; changed valid JSON is sent next, broken JSON or an API-rejected edit rolls back to `last_good` with a note, and every turn appends a `[harness]` meter line and UI event.

## Subtasks

### 02.1 Transcript editing and rollback

- **Bad path -- broken JSON.** Given the model writes invalid JSON to `transcript.json`, when the next request is prepared, then the harness restores `last_good` and adds a `[harness]` note; invariant: broken edits never reach the API. `[TZ.md §3 FR-05, FR-06]`
- **Bad path -- API rejection.** Given a valid edited transcript is rejected by the model API with 4xx, when the request fails, then the harness restores `last_good`, notes the rejection and retries once; invariant: a rejected edit cannot loop forever. `[TZ.md §3 FR-06]`
- **Bad path -- harness overwrites edit.** Given the model edits `transcript.json` during a bash call, when tool results are appended, then the edited messages are kept and tool results are appended to them; invariant: harness writes do not clobber a model edit. `[TZ.md §3 FR-05]`
- **Happy path -- edit adopted and meter shown.** Given the model removes old messages through bash, when the next turn runs, then the request contains only its edited messages and a `[harness]` meter line; invariant: session JSONL remains append-only for UI history. `[TZ.md §3 FR-05, FR-07, FR-08]`

## Exit gate G2

Unit tests pass transcript parsing/adoption and meter formatting; fake-model smoke passes edit adoption, broken JSON rollback and API rejection rollback.

## Verification evidence

`python3 scripts/smoke_fake_model.py` (PASS: 28 journal events, 8 meters, 4 edits) + `blood-0.0.25 test` (16 passed, 0 failed) | adopted transcript edit sent next, broken JSON and 4xx edits roll back to last_good with `[harness]` notes, meter emitted after every turn | fake OpenAI endpoint; real model smoke observed 4 adopted edits and 12 meters via web UI
