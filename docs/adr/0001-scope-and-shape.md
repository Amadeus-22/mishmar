# 0001 — Scope and shape

## Context
The suite is growing one Go tool at a time: shomer (code, deps, secrets), galah
(external surface), and more to come. Each runs on its own and emits normalized
JSON. A repository that wants its whole security posture now has to invoke
several tools, each differently, and reconcile several outputs and several
pass/fail decisions. That does not scale as the suite grows.

## Decision
mishmar (Hebrew: *a guard post, a watch*) is a layer **above** the tools, not
another tool beside them. It orchestrates the suite: runs each configured tool
(or reads a report it already wrote), maps every tool's JSON through an
**adapter** into one merged `Finding`, applies **one policy** across all of
them, and emits **one report**. It reimplements no scanning or probing — it
coordinates and speaks for the whole suite.

The parts are orthogonal, mirroring shomer and galah one level up:

- an **adapter** knows one tool's JSON and maps it to `Finding`; it knows
  nothing about the policy or the report;
- the **policy** sees only severities; it knows nothing about which tool found what;
- the **report** sees only the merged posture; it knows nothing about how it was gathered.

Adding a tool is one adapter file calling `register`. Every adapter's `parse`
is a pure function, tested with a fixture, so mishmar's tests need no tool
installed. Config is declarative TOML read with the stdlib `tomllib` — zero
dependencies, like the Go cores.

## Consequences
- This layer is **pure Python**: orchestration, aggregation and reporting are
  Python's strength and complement the Go tools; the suite now spans both.
- A tool with a missing binary is skipped (the run degrades); unparseable output
  is an error. Both are surfaced, never silent.
- Each tool keeps its own gate for standalone use; mishmar's gate is the merged
  one for the suite. "Fail the build" lives in one place across every tool.
- Later increments — more adapters (permwatch, chainwatch), an HTML dashboard,
  a trend over runs — do not change the shape above.
