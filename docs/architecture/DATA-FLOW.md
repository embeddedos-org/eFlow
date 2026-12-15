# eFlow: Data flow

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Data objects and formats

| Object | Format | Producer | Consumer | Defined in | Cross-repository contract |
| --- | --- | --- | --- | --- | --- |
| Flow document | JSON object: `flow`, `version` (1), `nodes[]`, `edges[]` | Author, agent, or (planned) EoStudio | CLI, MCP tool, interpreter | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json), [`skills/eflow-validate/references/flow-format.md`](../../skills/eflow-validate/references/flow-format.md) | None. No EC row covers flow documents |
| Validation verdict | JSON object: `ok`, `errors[]`, `warnings[]`, and on success `flow`, `nodes`, `edges`; the CLI adds `path` | `validate_document()` via CLI or MCP tool | Agents, CI, humans | [`eflow/cli.py`](../../eflow/cli.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) | None (local) |
| Run result | JSON object: `ok`, `path`, `flow`, `ticks`, `warnings`, `log` | `run_command()` | Humans, tests | [`eflow/cli.py`](../../eflow/cli.py) | None (local) |
| Sink log | In-memory dict: `pwm_fan` and `gpio_led` lists of `(pin, value)`, `console` list of values | `_Node.step` | `run_flow()` caller | [`eflow/interpreter.py`](../../eflow/interpreter.py) | None (local) |
| Port values per tick | Dict keyed by `(node_id, port)` | `tick()` | Downstream nodes in the same tick | [`eflow/interpreter.py`](../../eflow/interpreter.py) | None (local) |
| MCP messages | Newline-delimited JSON-RPC 2.0; tool result is `{"content": [{"type": "text", "text": <verdict JSON>}]}` | MCP client, server | Server, client | [`eflow/mcp_server.py`](../../eflow/mcp_server.py) | None (MCP is an external protocol) |
| Registry manifest | JSON: `name`, `description`, `version`, `repository` | Maintainers | MCP registry; CI `server-json` job | [`server.json`](../../server.json) | None |

Port types in v1 are `float`, `int`, `bool`, `string`, `bytes`, `any` ([`docs/dataflow-design.md`](../dataflow-design.md)); `int` and `float` are mutually compatible and an edge touching `any` passes with a warning (`_types_compatible` in [`eflow/interpreter.py`](../../eflow/interpreter.py)).

## Flow diagram

Current state: data paths through the CLI and the MCP server.

```mermaid
flowchart LR
  FILE["Flow JSON file"] -->|"read bytes, UTF-8 decode, json.loads"| CLI["cli.py"]
  RPC["tools/call arguments.flow (object)"] --> TOOL["mcp_tools.eflow_validate"]
  CLI --> VD["validate_document"]
  TOOL --> VD
  VD --> STR["validate_structure: schema rules"]
  STR -->|"no errors"| LOAD["interpreter.load: semantic rules"]
  LOAD --> VERD["Verdict JSON: ok, errors, warnings"]
  STR -->|"errors"| VERD
  VERD -->|"stdout"| OUT1["CLI caller"]
  VERD -->|"result.content[0].text"| OUT2["MCP client"]
  LOAD -->|"run only, when ok"| RUN["run_flow: ticks in topological order"]
  RUN --> LOG["Sink log"]
  LOG -->|"stdout JSON"| OUT1
```

Inside one tick ([`eflow/interpreter.py`](../../eflow/interpreter.py), `tick`):

```mermaid
sequenceDiagram
  participant T as tick loop
  participant S as sensor.tmp117
  participant F as filter.moving_avg
  participant L as logic.threshold
  participant A as actuator.gpio_led
  T->>S: step with no inputs and the tick number
  S-->>T: out (float)
  T->>F: step with in = sensor out
  F-->>T: out (float)
  T->>L: step with in = filter out
  L-->>T: out (bool)
  T->>A: step with on = threshold out
  A-->>T: append pin and value to the gpio_led log
```

## Persistence

None. The CLI reads one flow file ([`eflow/cli.py`](../../eflow/cli.py), `Path(path).read_bytes()`) and writes only to stdout and stderr. The interpreter keeps node state in memory for one run ([`eflow/interpreter.py`](../../eflow/interpreter.py)). The MCP server reads stdin and writes stdout ([`eflow/mcp_server.py`](../../eflow/mcp_server.py)); its tool takes the document, not a path ([`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)). Nothing in [`eflow/`](../../eflow/) writes a file.

## Provenance and evidence records

| Record | Current state | Target |
| --- | --- | --- |
| Provenance of generated code (ADR-205) | No generator exists. The planned codegen contract says generated code carries a header with the flow name, version and the SHA-256 of the source JSON ([`docs/dataflow-design.md`](../dataflow-design.md) "Codegen contract (target)") | Drafts are labelled unapproved; generated device code is a Z0 artifact and needs the same traceability as other build outputs (ADR-205 decision 1; organisation `architecture.md` §5.3) |
| Test evidence (ADR-208) | CI job logs only ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)); no receipt file, no uploaded artifact | Typed receipts per EC06 fields (ADR-208 decision 2) and a named evidence store (ADR-208 decision 7) |
| Determinism | Same flow and tick count give the same output; topological order breaks ties by sorted node id (`_topo_sort` in [`eflow/interpreter.py`](../../eflow/interpreter.py)); tested by `test_sensor_deterministic` in [`tests/test_interpreter.py`](../../tests/test_interpreter.py) | Host simulation must match generated device behaviour ([`docs/dataflow-design.md`](../dataflow-design.md)); not verified, because no generator exists |
| Agent context provenance (EC14) | None | Fresh and provenanced context, approval bound to arguments, durable state (contract index EC14 minimum semantics) |

## Current state

Data moves in one direction per invocation: flow document in, verdict (and for `run`, a sink log) out. There is no network I/O, no persistence and no cross-invocation state. The sensor node does not read hardware; it computes a sine wave from the tick number ([`eflow/interpreter.py`](../../eflow/interpreter.py)). Actuator nodes record values; they drive nothing.

## Target state (v10.2.1)

- **EC14 Agent and context** (eFlow producer and authority, with eVera and eDB; consumers eSec and gateway units): agent manifest, task budget and retrieval policy with version, owner, model, tools, access rights, fresh and provenanced context, approval bound to arguments and durable state (contract index). Backlog: EI14, with EI02, EI09 and EI20 listed on the contract row.
- **Agent tool path**: "MCP or typed local API; allowlisted schemas, provenance-filtered context, eFlow and eSec approval tied to actual arguments" (organisation `architecture.md` §5.2).
- **Operator path on the gateway**: `eos-apid` to workflow (eFlow, Z2, if OD-9 selects it) to eSec policy to `eos-deviced` to the device receiver (organisation `architecture.md` §5.1). Results use the EC17 statuses, and "outcome unknown" is reconciled, never blindly retried (organisation `architecture.md` §5.2).
- **ADR-209 pipeline**: a flow that ends in an observation or event, so the EnviroSense sensor-to-event path can be authored in eFlow.

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-02: no EC14 artifact (agent manifest, task budget, retrieval policy) or schema in the repository | [`schema/`](../../schema/eflow-flow.schema.json) holds only the flow schema; contract index EC14 `current_schema_ref` is "none" | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-08: no node emits an observation or event record, so the ADR-209 sensor-to-event pipeline cannot be expressed | `REGISTRY` in [`eflow/interpreter.py`](../../eflow/interpreter.py); [`eflow/flows/`](../../eflow/flows/) end in `debug.console` and `actuator.gpio_led` | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-10: no typed test receipt and no named evidence store | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) has no artifact upload or receipt step; ADR-208 decisions 2 and 7 | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-16: the flow document is shared with EoStudio by design but has no contract row | [`docs/dataflow-design.md`](../dataflow-design.md) goal 3; contract index rows EC01 to EC19 | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
