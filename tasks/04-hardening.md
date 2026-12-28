---
id: "04"
title: "Production hardening: persisted errors, tool validation, retries and health"
priority: P0
status: done
depends_on: ["G1", "G2", "G3"]
gate_out: G4
tz: ["§3 FR-07, FR-08, FR-09, FR-12", "§4 NFR-01, NFR-03, NFR-04"]
scenarios: ["scenarios/hardening.feature"]
contracts: ["docs/contracts/harness.md"]
files: ["main.blood", "README.md", "AGENTS.md", "scripts/smoke_fake_model.py", "docs/contracts/harness.md"]
---

# 04 -- Production hardening: persisted errors, tool validation, retries and health

## Outcome

Agent errors persist in the journal and UI; unknown tools and malformed bash arguments never spawn bash; transient model failures retry boundedly; `/health` and security headers support operations; timeout input is clamped.

## Subtasks

### 04.1 Hardening

- **Bad path -- unknown tool or bad args.** Given the model requests a non-bash tool or empty arguments, when the loop handles it, then no process starts and an error tool result is returned; invariant: only valid bash calls run. `[TZ.md §3 FR-09]`
- **Bad path -- error lost on reload.** Given the model API returns a final 4xx, when the POST fails, then an `error` event is appended and rendered after reload; invariant: agent failures are durable in the journal. `[TZ.md §3 FR-08]`
- **Bad path -- timeout overflow.** Given `timeout_s` is huge, when converted to milliseconds, then it clamps to 86400 seconds; invariant: external timeout input cannot overflow. `[TZ.md §3 FR-09]`
- **Happy path -- retry and operations endpoints.** Given a transient 500 then success, when the agent loop runs, then it retries and completes; `/health` returns ok and HTML has CSP/nosniff/no-store headers; invariant: retries are bounded to network/408/429/5xx. `[TZ.md §3 FR-05, FR-07, FR-09]`

## Exit gate G4

18 unit tests and fake-model smoke pass (unknown tool, retry, health, headers, persisted error); `check`, `lint` (0 findings) and `build` succeed.

## Verification evidence

`blood-0.0.25 check && blood-0.0.25 lint && blood-0.0.25 test && blood-0.0.25 build` + `python3 scripts/smoke_fake_model.py` | check ok; 0 lint findings; 18 tests passed; build ok; smoke PASS (39 events, 11 meters, 4 edits, 1 error); retry of transient 500, unknown-tool rejection, /health, CSP/nosniff and persisted error verified | fake OpenAI endpoint for smoke; real model not needed for this gate
