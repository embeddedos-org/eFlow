# eFlow

Dataflow authoring for EmbeddedOS: describe an embedded application as a
graph of nodes and edges in JSON, then validate and simulate it on the host.

## Status

**Prototype (v0.1.0), host-side only.** What exists in this repository today:

- a flow interpreter that loads, validates, and runs a flow tick by tick
  (`eflow/interpreter.py`)
- a validate-before-run CLI with a JSON verdict on stdout (`eflow/cli.py`)
- a stdio MCP server exposing one read-only tool, `eflow_validate`
  (`eflow/mcp_server.py`, `eflow/mcp_tools.py`, `server.json`)
- the flow JSON Schema (`schema/eflow-flow.schema.json`)
- two example flows (`eflow/flows/`)
- a pytest suite (`tests/`) and the `eflow-validate` agent skill
  (`skills/eflow-validate/`)

**Not implemented yet (planned):** target code generation into the project
layout that `ebuild new` produces, the visual editors in
[EoStudio](https://github.com/embeddedos-org/EoStudio), and any on-device
runtime. Nothing in this repository runs on a device, and the interpreter is
not meant to ship to one. There is no package manifest yet, so run
everything from a checkout.

## What it does

- **Flow format.** A flow is a JSON document with `flow`, `version` (currently
  `1`), `nodes` (`id`, `type`, optional `params`), and `edges`
  (`"from": "<node-id>:<port>"`, `"to": "<node-id>:<port>"`). See
  `schema/eflow-flow.schema.json` and `docs/dataflow-design.md`.
- **Node registry.** Six node types: `sensor.tmp117`, `filter.moving_avg`,
  `logic.threshold`, `actuator.pwm_fan`, `actuator.gpio_led`, and
  `debug.console`. On the host, `sensor.tmp117` produces a deterministic
  simulated temperature wave, and the actuator and console nodes write to an
  output log instead of driving hardware.
- **Validation in two layers.** Structural checks that follow the JSON Schema
  (implemented without the `jsonschema` package), then semantic checks: known
  node types, port names and directions, port-type compatibility, every
  input driven by exactly one edge, parameter ranges, and no cycles (the
  cycle path is reported). Edges into an `any` port pass with a warning.
- **Deterministic simulation.** Nodes run in topological order once per
  tick, so the same flow and tick count always give the same output.
- **Agent-friendly output.** `python -m eflow validate` and `python -m eflow
  run` print one JSON object on stdout and human notes on stderr. Exit code
  `0` means valid; `2` means invalid, unreadable, or not JSON. `run` executes
  nothing if validation fails.
- **MCP tool.** `eflow_validate` takes the flow document itself (never a
  file path), validates it, and returns the same verdict shape as the CLI. It
  never executes the flow.

## Where it fits in EoS

In the EmbeddedOS architecture plan, eFlow sits in the Services layer, in the
workflows, agents, and MCP area. Today it is a host interpreter, CLI, and MCP
prototype. The planned direction is durable workflow and task execution plus
an MCP adapter. Visual authoring is planned to live inside EoStudio, with eBuild
project layouts as the generation target.

## Quick start

Requirements: Python 3.10 or newer (CI tests 3.10, 3.11, and 3.12). The
package uses only the standard library at runtime; the tests need `pytest`.

```bash
git clone https://github.com/embeddedos-org/eFlow.git
cd eFlow

# Validate a flow (does not execute it)
python -m eflow validate eflow/flows/temp_monitor.json

# Validate, then run for 20 ticks (default) and print the output log as JSON
python -m eflow run eflow/flows/fan_control.json --ticks 20

# Run the interpreter directly with a short human-readable summary
python -m eflow.interpreter eflow/flows/fan_control.json --ticks 5

# Start the MCP server (newline-delimited JSON-RPC 2.0 on stdin/stdout)
python -m eflow.mcp_server
```

Both example flows connect a `float` output to `debug.console`'s `any`
input, so the commands above report one "type safety is weakened" warning.
This is expected.

### Tests

These are the commands CI runs (`.github/workflows/ci.yml`):

```bash
pip install pytest
python -m pytest tests/ -v --tb=short
python -m eflow.interpreter eflow/flows/temp_monitor.json --ticks 5
python -m eflow.interpreter eflow/flows/fan_control.json --ticks 5
```

## Repository layout

| Path | Contents |
|---|---|
| `eflow/interpreter.py` | Flow loading, validation, node registry, tick runner |
| `eflow/cli.py`, `eflow/__main__.py` | `python -m eflow validate` / `run` |
| `eflow/mcp_server.py`, `eflow/mcp_tools.py` | stdio MCP server and the `eflow_validate` tool |
| `eflow/flows/` | Example flows: `temp_monitor.json`, `fan_control.json` |
| `schema/eflow-flow.schema.json` | JSON Schema for flow documents |
| `tests/` | pytest suite |
| `skills/eflow-validate/` | Agent skill and flow-format reference |
| `server.json` | MCP registry manifest (version must match `eflow/__init__.py`) |
| `docs/` | Design notes, a PR review note, and source copies of the GitHub Wiki pages |
| `llms.txt`, `llms-full.txt`, `AGENTS.md` | Summaries and guidance for AI agents |

## Documentation

- [Dataflow design](docs/dataflow-design.md): graph model, port types, node
  registry, and planned codegen
- [Flow format reference](skills/eflow-validate/references/flow-format.md)
- [eflow-validate skill](skills/eflow-validate/SKILL.md)
- [Agent guide](AGENTS.md)
- [Wiki sources](docs/wiki/Home.md): these pages were written before the
  prototype and still describe a documentation-only repository
- Platform maturity tracking: [`eos/STATUS.md`](https://github.com/embeddedos-org/eos/blob/master/STATUS.md)
- Related repositories: [EoStudio](https://github.com/embeddedos-org/EoStudio),
  [eos](https://github.com/embeddedos-org/eos),
  [organization profile](https://github.com/embeddedos-org/.github)

## Contributing

Open an issue in this repository before opening a pull request, and put a
closing keyword with that issue number (for example `Fixes #3`) in the pull
request body, as the [pull request template](.github/PULL_REQUEST_TEMPLATE.md)
requires. Keep changes focused, list the tests you ran, and do not describe
code generation or visual editing as available until they exist here.

Do not report suspected security vulnerabilities in a public issue. This
repository has no `SECURITY.md` yet; use GitHub's private security advisory
workflow where it is available.

## License

MIT. Copyright (c) 2024-2026 EmbeddedOS (EoS) Research Foundation. See
[LICENSE](LICENSE).
