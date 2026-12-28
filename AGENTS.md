# AGENTS.md — blood-harness

This is a Blood package (`package.blood` + `.blood` files). Run `blood-0.0.25 guide` / `blood-0.0.25 show` to inspect the language and stdlib.

## Toolchain

Use `blood-0.0.25` (system `blood` may be older):

```sh
blood-0.0.25 check
blood-0.0.25 test
blood-0.0.25 lint
blood-0.0.25 build
```

Inner loop: edit then `blood-0.0.25 test`. Finish gate: `check` + `lint` (+ `build` for binaries).

## Read the skill first

Before writing or changing `.blood` code, read [`skills/blood/SKILL.md`](skills/blood/SKILL.md) and the relevant reference in `skills/blood/references/` (`language.md`, `errors.md`, `packages.md`, `traps.md`). Upstream source: <https://github.com/anomalyco/blood/tree/dev/skills/blood>.

Blood is pre-alpha and has no back-compat promise before 1.0. Verify signatures with `blood-0.0.25 show <symbol>` / `blood-0.0.25 map '<glob>' --sig --docs` instead of guessing.

## Repo conventions

- `skills/**` is listed in `unloaded` in `package.blood`; keep it that way so upstream examples are not compiled.
- Do not add JavaScript frameworks or external assets to the web UI; server-rendered HTML + inline CSS, black and white only.
- One tool only: `bash` (optional `timeout_s`). Keep the core prompt minimal and flexible.
- The append-only JSONL file (`BLOOD_HARNESS_SESSION`) is the UI journal for the default session; `transcript.json` and `transcript.last_good.json` in the same directory hold model-editable context and rollback state. Named sessions live under `<session-dir>/sessions/<id>/` with the same layout. Do not add hidden in-memory state.
- The web UI stays server-rendered without `<script>` tags; session navigation uses plain links and forms in a black/white sidebar layout.
- Keep the prompt conditional: no word `skill` when no default-visible skill exists; optional sections only when present.
- Keep `blood-0.0.25 lint` at zero findings and tests passing before committing; run `python3 scripts/smoke_fake_model.py` after `blood-0.0.25 build`.
- Do not commit the built `blood_harness` binary (ignored in `.gitignore`).

## Smoke tests

```sh
# MCP server (modern handshake-free protocol)
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}' | ./blood_harness mcp

# MCP client against our own server
./blood_harness mcp-client list ./blood_harness mcp
./blood_harness mcp-client call bash '{"command":"echo ok"}' ./blood_harness mcp

# Web UI
BLOOD_HARNESS_PORT=8787 ./blood_harness serve
curl -s http://127.0.0.1:8787/
```
