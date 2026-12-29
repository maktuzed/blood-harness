# Skills

A skill is a directory `skills/<name>/SKILL.md` (with optional supporting files such as `references/` or `examples/`).

The harness prompt tells the model:

> Skills live in `./skills/<name>/SKILL.md`; read one with `bash` when it matches the task.

List them with:

```sh
./blood_harness skills [dir]
```

## Included skills

- [`blood/`](blood/SKILL.md) — upstream Blood language, package, error and trap reference, vendored from <https://github.com/anomalyco/blood/tree/dev/skills/blood> (branch `dev`, v0.0.26 snapshot), including `references/` and `examples/`. This is the canonical syntax reference for this repository. `skills/**` is excluded from compilation via `unloaded` in `package.blood`.
- The same skill is also shipped in the [pi-kit](https://github.com/maktuzed/pi-kit) Pi package (`maktuzed/pi-kit`, directory `blood/`).

## Adding a skill

Create `skills/<name>/SKILL.md` with YAML front matter:

```markdown
---
name: <name>
description: When to use this skill.
---

# Instructions
...
```

Keep each skill self-contained and short; put large examples under `skills/<name>/examples/`.

## License

`skills/blood/` is vendored from upstream Blood and is Copyright (c) 2026 Anomaly,
licensed under the MIT License (<https://github.com/anomalyco/blood/blob/dev/LICENSE>).
