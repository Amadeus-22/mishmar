<h1 align="center">mishmar</h1>

<p align="center"><em>One gate over the whole DevSecOps suite — run every tool, merge what they find, apply one policy, publish one report.</em></p>

<p align="center">
  <a href="https://github.com/Amadeus-22/mishmar/actions/workflows/ci.yml"><img src="https://github.com/Amadeus-22/mishmar/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/deps-0-success" alt="Zero dependencies">
  <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT">
</p>

<p align="center"><code>mishmar</code> (Hebrew: <em>a guard post, a watch</em>) is the layer above the suite. <a href="https://github.com/Amadeus-22/shomer">shomer</a> watches the code, deps and secrets; <a href="https://github.com/Amadeus-22/galah">galah</a> reveals the external surface. Each already emits normalized JSON. mishmar orchestrates them, merges every finding into one shape, decides pass/fail once, and speaks for all of them — the single pane of glass. The base tools are in Go; this layer that commands them is pure Python.</p>

---

## The problem

A repository shouldn't care that its security posture comes from several tools,
each with its own command, output and pass/fail decision. mishmar is the
conductor: add a tool, and the one gate and the one report cover it too. The
rule for *"fail the build"* lives in **one** place, across **every** tool.

## Where it sits

```mermaid
flowchart TB
  subgraph layer ["mishmar · orchestration layer · Python"]
    direction LR
    cfg([mishmar.toml]) --> run[runner]
    run --> adapters[adapters]
    adapters -->|merged Finding| policy[policy · one gate]
    adapters -->|merged Finding| report[report]
    policy --> code([exit 0 / 1])
    report --> out([text · JSON · Markdown])
  end
  shomer[["shomer (Go)<br/>code · deps · secrets"]] -->|JSON| run
  galah[["galah (Go)<br/>TLS · headers"]] -->|JSON| run
```

## Architecture

One adapter per tool translates that tool's JSON into the merged `Finding`;
nothing downstream learns which tool produced what.

| Part | Knows | Does **not** know |
|---|---|---|
| `adapter` | one tool's JSON | the policy, the report |
| `policy` | severities | which tool found what |
| `report` | the merged posture | how it was gathered |

```
mishmar/__main__.py   the CLI — wiring only
mishmar/model.py      the merged Finding / Posture (DRY)
mishmar/adapters/     one adapter per tool (shomer, galah, …) + registry
mishmar/config.py     declarative TOML: which tools + one policy (stdlib tomllib)
mishmar/runner.py     run each tool (or read its report), collect, merge
mishmar/policy.py     "fail on severity N" across the whole suite
mishmar/report.py     text · JSON · Markdown (a separate concern)
```

## Design principles

- **A layer, not another tool** — mishmar reimplements no scanning; it coordinates and speaks for the suite.
- **Orthogonal** — the table above; adapters, policy and report stay decoupled.
- **Open/closed** — adding a tool is *one adapter file* calling `register`.
- **Pure adapters** — every `parse` is a pure function tested with a fixture; the suite's tools need not be installed to test mishmar.
- **Graceful degradation** — a missing tool is *skipped*, bad output is an *error*; both are surfaced, never silent.
- **Zero dependencies** — standard library only, TOML via `tomllib`.

## Run

```bash
python -m mishmar -c examples/mishmar.toml                 # text, exit 1 on breach
python -m mishmar -c examples/mishmar.toml -f markdown     # PR-comment report
python -m mishmar -c examples/mishmar.toml -f json         # merged posture
python -m mishmar -c examples/mishmar.toml --fail-on none  # report only
```

Each tool entry either **runs a command** (read JSON from its stdout) or
**reads a report file** a previous step wrote:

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

## The suite

| Layer | Project | Role | Stack |
|---|---|---|---|
| orchestration | **mishmar** (this) | run all · merge · one gate · one report | Python |
| base | [shomer](https://github.com/Amadeus-22/shomer) | code, dependencies, secrets | Go |
| base | [galah](https://github.com/Amadeus-22/galah) | external surface: TLS, headers | Go |

## Roadmap

- [x] Core — adapters (shomer, galah), merged policy, text/JSON/Markdown report
- [ ] Adapters for permwatch and chainwatch
- [ ] HTML dashboard and a trend over runs

## Tests

```bash
python -m unittest discover -s tests
```

No tool needs to be installed: every adapter is a pure function driven by a
fixture, and the runner is tested by reading report files.
