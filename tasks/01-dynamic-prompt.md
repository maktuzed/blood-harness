---
id: "01"
title: "Dynamic prompt, skills catalog and manual skill invocation"
priority: P0
status: done
depends_on: []
gate_out: G1
tz: ["§3 FR-01, FR-02, FR-03, FR-04", "§4 NFR-01, NFR-02"]
scenarios: ["scenarios/prompt.feature", "scenarios/skills.feature"]
contracts: ["docs/contracts/harness.md"]
files: ["main.blood", "README.md", "AGENTS.md"]
---

# 01 -- Dynamic prompt, skills catalog and manual skill invocation

## Outcome

The system prompt is conditional and minimal; default-visible skills appear as name, description and path; manual-only skills expand through `/skill:name`.

## Subtasks

### 01.1 Conditional prompt and skills

- **Bad path -- no skills mention.** Given no default-visible skill exists, when the prompt is built, then it contains no word `skill`; invariant: prompt sections appear only when present. `[TZ.md §3 FR-01, FR-02]`
- **Bad path -- manual-only skill leaked.** Given a skill has `disable-model-invocation: true`, when the catalog is built, then the skill is omitted; invariant: manual-only skills never appear in the catalog. `[TZ.md §3 FR-02, FR-03]`
- **Bad path -- unknown manual skill.** Given a request starts with `/skill:missing`, when the web post is handled, then it returns an error and no model call; invariant: unknown skills are rejected before the agent loop. `[TZ.md §3 FR-03]`
- **Happy path -- catalog and manual expansion.** Given a default-visible skill and a manual-only skill, when the prompt is built and `/skill:name` is sent, then the catalog lists only the visible skill and the request contains the full manual skill text; invariant: one core rule and at most one catalog section. `[TZ.md §3 FR-01, FR-03, FR-04]`

## Exit gate G1

Unit tests prove prompt conditionality, skill frontmatter parsing, manual expansion and unknown-skill rejection.

## Verification evidence

`blood-0.0.25 test` (16 passed, 0 failed) + `python3 scripts/smoke_fake_model.py` (PASS: 28 journal events, 8 meters, 4 edits) | prompt has no `skill` with no visible skills, manual-only catalog hidden, `/skill:manual` expands full text, unknown `/skill:missing` returns 400 before model | fake OpenAI endpoint in smoke; unit tests run with blood-0.0.25
