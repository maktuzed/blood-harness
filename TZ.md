# blood-harness P0/P1 -- Technical Specification

## 1. Purpose and scope

Extend `blood-harness` so its model-facing core beats FreeHand's minimal core without copying providers, desktop UI or a large JavaScript frontend. One `bash` tool, black/white server-rendered UI, append-only JSONL journal.

## 2. Architecture

| Element | Responsibility |
|---|---|
| `main.blood` | agent loop, dynamic prompt, skills, editable transcript, meter, bash tool, web UI, MCP server/client |
| `session.jsonl` | append-only journal for UI history and usage totals |
| `transcript.json` | model-editable OpenAI chat messages (excluding the system prompt) |
| `transcript.last_good.json` | last accepted transcript used for rollback |
| `BLOOD_HARNESS_SESSION` parent | `.blood-harness` state directory: transcript, last_good, log/outputs, mcp.json |
| `skills/<name>/SKILL.md` | skill files; default-visible catalog entries or manual-only when `disable-model-invocation: true` |

## 3. Functional requirements

- FR-01. The prompt is assembled from conditional sections: a minimal core always, a skills catalog only when default-visible skills exist, project instructions only when `AGENTS.md` exists, and MCP server names only when `.blood-harness/mcp.json` exists.
- FR-02. If no default-visible skill exists, the prompt contains no word `skill`; default-visible skills appear as name, minimal description and path only.
- FR-03. A skill with `disable-model-invocation: true` is omitted from the catalog; `/skill:name ...` expands the full skill text into the user request as `<skill name=... location=...>...</skill>` followed by the remaining text.
- FR-04. The core prompt tells the model its editable context path, that bash can edit it, that a changed version is sent next, and that a reply without a tool call ends the task.
- FR-05. The harness writes `transcript.json` after each turn; before the next model request it adopts a changed valid transcript and injects the emitted messages instead of its own history.
- FR-06. Valid transcripts are saved to `transcript.last_good.json` after an accepted turn; an invalid JSON transcript or an API-rejected adopted edit rolls back to `last_good` and appends a model-visible `[harness]` note.
- FR-07. After each model turn the harness appends one `[harness] turn N | context X tok | in ... / out ... | elapsed ...ms` line to the transcript and journal; usage comes from the API response with an estimate fallback.
- FR-08. The UI renders meter events and transcript-edit events from the append-only journal; reset clears the journal and transcript state.
- FR-09. The `bash` tool accepts an optional `timeout_s` per call; commands run in their own process group, combined stdout/stderr is returned with exit code, elapsed time and output path, and timeout kills the process group with exit 124 and partial output.
- FR-10. Full bash output is saved under `<session-dir>/log/outputs/`; the model sees a capped excerpt plus the saved path.
- FR-11. First-message context adds an environment section, project `AGENTS.md` instructions capped at 40000 chars, the skills catalog, and named MCP servers from `<session-dir>/mcp.json` with `blood-harness mcp-client` commands; each optional section appears only when present.
- FR-12. The MCP server exposes the `bash` tool with `command` and optional `timeout_s`, uses the same process-group timeout and output-saving behavior, and `mcp-client list|call` remains the external MCP bridge.

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Keep one `bash` tool, black/white server-rendered HTML without JavaScript frameworks, and concise model-facing prose. |
| NFR-02 | All state is on disk: journal is append-only for UI history; transcript and last_good are atomic text files; no hidden in-memory source of truth. |
| NFR-03 | Unit tests cover prompt conditionality, skills, transcript parsing and rollback, meter formatting and bash timeout; fake-model smoke covers full-loop behavior. |
| NFR-04 | `blood-0.0.25 check` passes, `blood-0.0.25 lint` reports zero findings and the built binary is not committed. |

## 5. Fixed contracts

`docs/contracts/harness.md` fixes transcript shape, meter format, session event kinds and prompt section rules.
