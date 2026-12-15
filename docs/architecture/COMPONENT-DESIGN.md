# eFlow: Component design

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Component table

Owner column: [`.github/CODEOWNERS`](../../.github/CODEOWNERS) assigns an owner only to `/.github/workflows/`. No other path has a named owner, so "eFlow maintainers (unnamed)" is written where CODEOWNERS is silent.

| Component | Path | Responsibility | Owner |
| --- | --- | --- | --- |
| Package metadata | [`eflow/__init__.py`](../../eflow/__init__.py) | Holds `__version__ = "0.1.0"` | eFlow maintainers (unnamed) |
| Module entry | [`eflow/__main__.py`](../../eflow/__main__.py) | `python -m eflow` calls `cli.main()` | eFlow maintainers (unnamed) |
| Interpreter and semantic validator | [`eflow/interpreter.py`](../../eflow/interpreter.py) | `REGISTRY` of node types; `load()` (ids, types, ports, port-type compatibility, single driver per input, parameter ranges, acyclicity with cycle path); `tick()`; `run_flow()`; a small `main()` for direct runs | eFlow maintainers (unnamed) |
| Structural validator and CLI | [`eflow/cli.py`](../../eflow/cli.py) | `validate_structure()` mirrors the JSON Schema without the `jsonschema` package; `validate_document()` runs both layers; `validate` and `run` subcommands with a JSON verdict on stdout | eFlow maintainers (unnamed) |
| MCP tool | [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) | `TOOL_DEFINITION` for `eflow_validate` (annotation `readOnlyHint: true`) and its handler, which calls `validate_document()` | eFlow maintainers (unnamed) |
| MCP server | [`eflow/mcp_server.py`](../../eflow/mcp_server.py) | Newline-delimited JSON-RPC 2.0 over stdio; methods `initialize`, `tools/list`, `tools/call`, `ping` | eFlow maintainers (unnamed) |
| Flow schema | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) | JSON Schema (draft-07) for flow documents, `version` const 1 | eFlow maintainers (unnamed) |
| Example flows | [`eflow/flows/`](../../eflow/flows/) | `temp_monitor.json`, `fan_control.json` | eFlow maintainers (unnamed) |
| MCP registry manifest | [`server.json`](../../server.json) | Registry name, description, version | eFlow maintainers (unnamed) |
| Agent skill | [`skills/eflow-validate/`](../../skills/eflow-validate/SKILL.md) | Validate-before-run discipline and flow-format reference | eFlow maintainers (unnamed) |
| Tests | [`tests/`](../../tests/) | pytest modules for interpreter, CLI, schema, MCP server and tool | eFlow maintainers (unnamed) |
| CI | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml) | Tests, smoke runs, `server.json` check, workflow guard, linked-issue policy | Workflow files: owner listed in CODEOWNERS |

## Public interfaces

| Interface | Shape | Defined in |
| --- | --- | --- |
| CLI `validate` | `python -m eflow validate <flow.json>`; JSON verdict on stdout; exit 0 valid, 2 invalid or unreadable | [`eflow/cli.py`](../../eflow/cli.py) `validate_command` |
| CLI `run` | `python -m eflow run <flow.json> [--ticks N]` (default 20); validates first, executes only a valid flow, emits `{"ok", "ticks", "warnings", "log"}` | [`eflow/cli.py`](../../eflow/cli.py) `run_command` |
| Direct interpreter run | `python -m eflow.interpreter <flow.json> [--ticks N]`; prints the last five entries per sink | [`eflow/interpreter.py`](../../eflow/interpreter.py) `main` |
| MCP server | `python -m eflow.mcp_server`; protocol version string `2026-07-28`; server name `eflow-mcp` | [`eflow/mcp_server.py`](../../eflow/mcp_server.py) |
| MCP tool `eflow_validate` | Input `{"flow": <object>}` (the document, never a path); result text is the CLI verdict shape | [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) |
| Python library | `load(flow)`, `tick(...)`, `run_flow(flow, ticks)`, `FlowError`, `REGISTRY`, `FLOW_VERSION`; `validate_structure`, `validate_document` | [`eflow/interpreter.py`](../../eflow/interpreter.py), [`eflow/cli.py`](../../eflow/cli.py) |
| Flow document | `flow`, `version` (1), `nodes[]` (`id`, `type`, optional `params`), `edges[]` (`from`, `to` as `<node-id>:<port>`) | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) |

### Node registry (current)

| Type | Inputs | Outputs | Host behaviour |
| --- | --- | --- | --- |
| `sensor.tmp117` | none | `out: float` | `25.0 + 5.0 * sin(tick * 0.5)` (simulated) |
| `filter.moving_avg` | `in: float` | `out: float` | Moving average, `window` 1 to 2^31-1, default 8 |
| `logic.threshold` | `in: float` | `out: bool` | Hysteresis around `level` (default 25.0) and `hysteresis` (default 1.0) |
| `actuator.pwm_fan` | `duty: float` | none | Appends `(pin, duty)` to the `pwm_fan` log |
| `actuator.gpio_led` | `on: bool` | none | Appends `(pin, on)` to the `gpio_led` log |
| `debug.console` | `in: any` | none | Appends the value to the `console` log |

Source: `REGISTRY` and `_Node.step` in [`eflow/interpreter.py`](../../eflow/interpreter.py). The design names a `net` domain ([`docs/dataflow-design.md`](../dataflow-design.md)); no `net.*` node type is registered.

## Component diagram

```mermaid
flowchart TB
  MAIN["eflow/__main__.py"] --> CLI["eflow/cli.py: validate_structure, validate_document, run_command"]
  SRV["eflow/mcp_server.py: JSON-RPC dispatch"] --> TOOL["eflow/mcp_tools.py: eflow_validate"]
  TOOL --> CLI
  CLI --> INT["eflow/interpreter.py: load, tick, run_flow"]
  INT --> REG["REGISTRY: six node types"]
  SCHEMA["schema/eflow-flow.schema.json"] -.->|"mirrored by"| CLI
  TESTS["tests/*.py"] --> CLI
  TESTS --> INT
  TESTS --> SRV
  SJ["server.json"] -.->|"version must match"| INIT["eflow/__init__.py"]
```

Note: the MCP path reaches only `validate_document()`; `run_command` and `run_flow` are not imported by [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) or [`eflow/mcp_server.py`](../../eflow/mcp_server.py).

## Extension points

| Extension | How it is done today | Constraint |
| --- | --- | --- |
| New node type | Add a `NodeSpec` to `REGISTRY` and a branch in `_Node.step` ([`eflow/interpreter.py`](../../eflow/interpreter.py)); add parameter checks to `_check_params` if the step reads parameters | New domains need an eFlow maintainer's sign-off ([`docs/dataflow-design.md`](../dataflow-design.md)) |
| New port type | Edit `_types_compatible` and `_NUMERIC` | v1 types are `float`, `int`, `bool`, `string`, `bytes`, `any` |
| New flow version | Change `FLOW_VERSION` and the schema `version` const together | Migration is an open question in [`docs/dataflow-design.md`](../dataflow-design.md) |
| New MCP tool | Add a definition and handler beside [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) and dispatch it in `_handle_tools_call` | Today the server lists exactly one tool |
| Code generation backend | Not present | Planned contract in [`docs/dataflow-design.md`](../dataflow-design.md) "Codegen contract (target)" |

## Current state

The repository is a single Python package with no plug-in mechanism: node types, port types and MCP tools are extended by editing source. Validation is shared: the CLI and the MCP tool both call `validate_document()` ([`eflow/cli.py`](../../eflow/cli.py)), so they give the same verdict for the same document. The interpreter keeps cross-tick state only where a node declares it (moving-average window, threshold latch) in `_Node` ([`eflow/interpreter.py`](../../eflow/interpreter.py)).

## Target state (v10.2.1)

| Target component | Source | Notes |
| --- | --- | --- |
| Durable task executor (task ID, checkpoints, cancellation, unknown-result reconciliation) | organisation `architecture.md` §5.4 "Agents"; OD-9; EI14 | Only if OD-9 selects eFlow. Must stay separate from ebuild task execution (organisation `architecture.md` §5.3) |
| EC14 artifacts: agent manifest, task budget, retrieval policy | contract index EC14; EI14 | Producer role shared with eVera and eDB |
| Agent code moved from eAI | EI20; ADR-207 decision 4 | Lands with Z3 admission rules (EI14) |
| MCP adapter, `eos-mcpd` | organisation `architecture.md` gateway unit table; EI14 | Owner "eFlow / eSec", Z3 boundary |
| Target code generator emitting the `ebuild new` project shape | [`docs/dataflow-design.md`](../dataflow-design.md); organisation `architecture.md` §5.3 (Z0 artifact) | No organisation backlog item names it |

```mermaid
flowchart LR
  subgraph TODAY["Today (host only)"]
    V["Validator"] --> S["Tick simulator"]
    V --> M["MCP eflow_validate"]
  end
  subgraph TARGET["Target (v10.2.1), not built"]
    W["Durable workflow Z2 (OD-9)"]
    A["Agent code from eAI, Z3 (EI20)"]
    MC["eos-mcpd Z3 boundary"]
    G["Code generator: Z0 artifact"]
  end
  V -.-> G
  V -.-> W
  M -.-> MC
```

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-04: the design places eFlow workflow in Z2 and agents and MCP in Z3 "separate from eFlow", yet moves agent code into eFlow (EI20) and makes eFlow co-owner of `eos-mcpd`; it does not say how one repository ships Z2 and Z3 parts with separate identities | organisation `architecture.md` §5.1 runtime view, §5.3 Z3 row, gateway unit table; ADR-207 decision 4; today the MCP server and interpreter share one package ([`eflow/`](../../eflow/)) | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-05: no landing area, module plan or acceptance test for agent code arriving from eAI | EI20 lists eFlow as owner; no agent module under [`eflow/`](../../eflow/) | EI20 ([eAI#199](https://github.com/embeddedos-org/eAI/issues/199)) |
| EF-GAP-08: no node type emits an observation or event, so the ADR-209 "sensor-to-event pipeline" claim has no node to end in | `REGISTRY` in [`eflow/interpreter.py`](../../eflow/interpreter.py) has only actuator and console sinks; ADR-209 context | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-13: no named owner for source, schema and test paths | [`.github/CODEOWNERS`](../../.github/CODEOWNERS) | OD-7; EI12 ([embeddedos-stack#69](https://github.com/embeddedos-org/embeddedos-stack/issues/69)) |
