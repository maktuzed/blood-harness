---
id: "05"
title: "Multi-session sidebar and responsive server-rendered UI"
priority: P1
status: done
depends_on: ["G4"]
gate_out: G5
tz: ["§3 FR-08", "§4 NFR-01, NFR-02, NFR-03, NFR-04"]
scenarios: ["scenarios/sessions.feature"]
contracts: ["docs/contracts/harness.md"]
files: ["main.blood", "README.md", "AGENTS.md", "scripts/smoke_fake_model.py", "docs/contracts/harness.md"]
---

# 05 -- Multi-session sidebar and responsive server-rendered UI

## Outcome

Users can pick and create isolated sessions in a left sidebar; routing is native links/forms, each named session owns its journal/transcript/outputs, and the UI is responsive black/white server HTML without scripts.

## Subtasks

### 05.1 Sessions and native UI

- **Bad path -- path escape or unknown session.** Given an invalid or missing session id, when `/s/<id>` is opened or posted, then 404 is returned; invariant: ids are validated `[A-Za-z0-9_-]{1,64}` and named sessions live only under `<session-dir>/sessions/`. `[TZ.md §3 FR-08, §4 NFR-02]`
- **Happy path -- isolated named sessions.** Given a new chat is created via `/new` and receives a message, when the session is viewed, then it has separate journal/transcript/outputs, appears in the sidebar with first-message title, and reset clears only active session; invariant: default session state stays untouched. `[TZ.md §3 FR-08, §4 NFR-02]`
- **Happy path -- responsive native layout.** Given the active page renders, when inspected, then sidebar, sticky composer, anchor target and forms are plain HTML/CSS without `<script>`; invariant: black/white server-rendered UI only. `[TZ.md §4 NFR-01]`

## Exit gate G5

19 unit tests and fake-model smoke pass including `/new`, isolated named session, sidebar links and per-session reset; `check`, `lint` (0 findings) and `build` succeed.

## Verification evidence

`blood-0.0.25 check && blood-0.0.25 lint && blood-0.0.25 test && blood-0.0.25 build` + `python3 scripts/smoke_fake_model.py` | check ok; 0 lint findings; 19 tests passed; build ok; smoke PASS (39 events, 11 meters, 4 edits, 1 error, session switch ok); new session isolated and reset only active, sidebar lists it, no script tag | fake OpenAI endpoint; browser visual check not automated
