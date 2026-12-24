<h1 align="center">mishmar</h1>

<p align="center">One gate over the whole DevSecOps suite: run every tool, merge what they find, apply one policy, publish one report.</p>

<p align="center"><code>mishmar</code> (Hebrew: <em>a guard post, a watch</em>) is the layer above the suite. <a href="https://github.com/Amadeus-22/shomer">shomer</a> watches the code, deps and secrets; <a href="https://github.com/Amadeus-22/galah">galah</a> reveals the external surface. Each already emits normalized JSON. mishmar orchestrates them, merges every finding into one shape, decides pass/fail once, and speaks for all of them — the single pane of glass for the suite. The base tools are in Go; this layer that commands them is pure Python.</p>

## Why a layer

A repository shouldn't care that posture comes from several tools, each with its
own command and output. mishmar is the conductor: add a tool, and the one gate
and the one report cover it too. The rule for "fail the build" lives in **one**
place, across **every** tool.

## How it is built

The parts are **orthogonal** — each knows only its own job, the same shape
shomer and galah hold, one level up:

| Part | Knows | Does not know |
|---|---|---|
| **adapter** | one tool's JSON | the policy, the report |
| **policy** | severities | which tool found what |
| **report** | the merged posture | how it was gathered |

Adding a tool to the suite is **one adapter file** that calls `register` —
nothing else changes (open/closed). Every adapter's `parse` is a **pure
function**, so it is tested with a fixture and never needs the tool installed.

```
mishmar/__main__.py   the CLI — wiring only
mishmar/model.py      the merged Finding / Posture shape (DRY)
mishmar/adapters/     one adapter per tool (shomer, galah, …) + registry
mishmar/config.py     declarative TOML: which tools, one policy (stdlib tomllib)
mishmar/runner.py     run each tool (or read its report), collect, merge
mishmar/policy.py     "fail on severity N" across the whole suite
mishmar/report.py     text / JSON / Markdown — a separate concern
```

**Zero dependencies** — standard library only, like the Go cores.

## Run

```bash
python -m mishmar -c examples/mishmar.toml                 # text, exit 1 on breach
python -m mishmar -c examples/mishmar.toml -f markdown     # PR-comment report
python -m mishmar -c examples/mishmar.toml -f json         # merged posture, for a dashboard
python -m mishmar -c examples/mishmar.toml --fail-on none  # report only, never fails
```

Each tool entry in the config either **runs a command** and reads JSON from its
stdout, or **reads a report file** a previous step wrote:

```toml
[mishmar]
fail_on = "high"            # low | medium | high | critical | none

[[tools]]
name = "shomer"
command = ["go", "run", "github.com/Amadeus-22/shomer/cmd/shomer@latest", "-target", ".", "-fail-on", "none", "-format", "json"]

[[tools]]
name = "galah"
report = "galah.json"       # read a report instead of running
```

A tool whose binary is missing is **skipped** (the run degrades); unparseable
output is an **error**. Both show in the report — never silent.

## The suite

| Layer | Project | Role |
|---|---|---|
| orchestration | **mishmar** (this) | run all, merge, one gate, one report |
| base | [shomer](https://github.com/Amadeus-22/shomer) | code, dependencies, secrets (Go) |
| base | [galah](https://github.com/Amadeus-22/galah) | external surface: TLS, headers (Go) |

## Tests

```bash
python -m unittest discover -s tests
```

No tool needs to be installed: every adapter is a pure function driven by a
fixture, and the runner is tested by reading report files.
