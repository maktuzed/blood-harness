---
id: "03"
title: "bash parity, task context, named MCP config and UI events"
priority: P1
status: done
depends_on: ["G1", "G2"]
gate_out: G3
tz: ["§3 FR-09, FR-10, FR-11, FR-12", "§4 NFR-01, NFR-02, NFR-04"]
scenarios: ["scenarios/bash.feature", "scenarios/context.feature", "scenarios/ui.feature"]
contracts: ["docs/contracts/harness.md"]
files: ["main.blood", "README.md", "AGENTS.md", "scripts/smoke_fake_model.py"]
---

# 03 -- bash parity, task context, named MCP config and UI events

## Outcome

`bash` takes `timeout_s`, kills its process group, returns combined elapsed output and saves full output; first-message context is conditional; MCP servers come from named config; the UI shows meter and transcript edits.

## Subtasks

### 03.1 Bash, context and UI

- **Bad path -- timeout descendants.** Given a timed-out command spawned a background child, when the timeout fires, then the process group is killed and exit 124 is reported; invariant: no lingering child holds the output pipe. `[TZ.md §3 FR-09]`
- **Bad path -- partial output lost.** Given a command prints before hanging, when it times out, then the partial output is kept and saved; invariant: timeout never discards captured bytes. `[TZ.md §3 FR-09, FR-10]`
- **Bad path -- optional context leaks.** Given no skills, no `AGENTS.md` and no MCP config, when context is built, then no optional section appears; invariant: each optional section is conditional. `[TZ.md §3 FR-11]`
- **Happy path -- parity, context, MCP note and UI events.** Given skills, `AGENTS.md` and named MCP servers exist, when a turn runs, then context lists each, full output is saved under `log/outputs`, and the UI renders meter and transcript-edit events; invariant: UI stays black/white server HTML without scripts. `[TZ.md §3 FR-09, FR-10, FR-11, FR-12]`

## Exit gate G3

Unit tests and fake-model smoke pass; `blood-0.0.25 check`, `lint` (zero findings) and `build` succeed.

## Verification evidence

`blood-0.0.25 check && blood-0.0.25 lint && blood-0.0.25 test && blood-0.0.25 build` + `python3 scripts/smoke_fake_model.py` | check ok; 0 lint findings; 16 tests passed; build ok; smoke PASS; mcp-client timeout_ms returned exit 124 with partial output; real farm-16k UI smoke rendered meter and transcript-edit events | local toolchain blood-0.0.25; MCP smoke used local binary; real model limited to max 12 steps
