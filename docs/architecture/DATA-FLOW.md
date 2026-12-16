# eFlow: Data flow

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Data objects and formats

| Object | Format | Producer | Consumer | Defined in | Cross-repository contract |
| --- | --- | --- | --- | --- | --- |
| Flow document | UTF-8 JSON object: `flow`, `version` (1), `nodes[]`, `edges[]`; no other keys | Author, agent, or (planned) EoStudio | CLI, MCP tool, interpreter | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json), [`skills/eflow-validate/references/flow-format.md`](../../skills/eflow-validate/references/flow-format.md) | None. No EC row covers flow documents (EI29) |
| Validation verdict (CLI) | JSON, `indent=2`: failure `{ok: false, path, errors[], warnings[]}`; success `{ok: true, path, flow, nodes, edges, warnings[]}` (`nodes` and `edges` are counts) | `validate_command()` | Agents, CI, humans | [`eflow/cli.py`](../../eflow/cli.py) | None (local) |
| Validation verdict (MCP) | Same as the CLI verdict without `path` | `eflow_validate()` | MCP clients | [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) | None (local; EF-GAP-21) |
| Run result | JSON, `indent=2`: `{ok, path, flow, ticks, warnings, log}`; `log` maps sink names to arrays; `(pin, value)` tuples are emitted as two-element JSON arrays | `run_command()` | Humans, tests | [`eflow/cli.py`](../../eflow/cli.py) | None (local) |
| Sink log | In-memory `Dict[str, List[Any]]`: `pwm_fan` and `gpio_led` lists of `(pin, value)`, `console` list of values; a key exists only once its sink has run | `_Node.step` | `run_flow()` caller | [`eflow/interpreter.py`](../../eflow/interpreter.py) | None (local) |
| Port values per tick | `Dict[(node_id, port), value]`, rebuilt every tick | `tick()` | Downstream nodes in the same tick | [`eflow/interpreter.py`](../../eflow/interpreter.py) | None (local) |
| Node state | `_Node._window` (`deque`, `maxlen=window`) and `_Node._last_bool` | `_Node.__init__`, `step` | The same node on the next tick | [`eflow/interpreter.py`](../../eflow/interpreter.py) | None (local) |
| MCP messages | Newline-delimited JSON-RPC 2.0, one object per line, no batches; tool result `{"content": [{"type": "text", "text": <verdict JSON>}]}` | MCP client, server | Server, client | [`eflow/mcp_server.py`](../../eflow/mcp_server.py) | None (MCP is an external protocol) |
| Registry manifest | JSON: `name`, `description`, `version`, `repository` | Maintainers | MCP registry; CI `server-json` job | [`server.json`](../../server.json) | None |

Port types in v1 are `float`, `int`, `bool`, `string`, `bytes`, `any` ([`docs/dataflow-design.md`](../dataflow-design.md)); `int` and `float` are mutually compatible and an edge touching `any` passes with a warning (`_types_compatible` in [`eflow/interpreter.py`](../../eflow/interpreter.py)). No registered node has a `string`, `bytes` or `int` port today, so those types are accepted by the type rule but unused (`REGISTRY`).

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

Inside one tick of `fan_control.json` ([`eflow/interpreter.py`](../../eflow/interpreter.py), `tick`; [`eflow/flows/fan_control.json`](../../eflow/flows/fan_control.json)). `load()` returns the order `temp`, `smooth`, `console`, `hot`, `led`; `console` and `hot` both wait only on `smooth`, and the tie is broken by node id:

```mermaid
sequenceDiagram
  participant T as tick loop
  participant S as temp (sensor.tmp117)
  participant F as smooth (filter.moving_avg)
  participant C as console (debug.console)
  participant L as hot (logic.threshold)
  participant A as led (actuator.gpio_led)
  T->>S: step with no inputs and the tick number
  S-->>T: out (float)
  T->>F: step with in = temp out
  F-->>T: out (float)
  T->>C: step with in = smooth out
  C-->>T: append value to the console log
  T->>L: step with in = smooth out
  L-->>T: out (bool)
  T->>A: step with on = hot out
  A-->>T: append PC13 and value to the gpio_led log
```

## Persistence

None. The CLI reads one flow file ([`eflow/cli.py`](../../eflow/cli.py), `Path(path).read_bytes()`) and writes only to stdout and stderr. The interpreter keeps node state in memory for one run ([`eflow/interpreter.py`](../../eflow/interpreter.py)). The MCP server reads stdin and writes stdout ([`eflow/mcp_server.py`](../../eflow/mcp_server.py)); its tool takes the document, not a path ([`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)). Nothing in [`eflow/`](../../eflow/) writes a file. The only files read at run time are the flow file named on the command line and, in the direct interpreter entry, the same file opened with `encoding="utf-8"` (`main` in [`eflow/interpreter.py`](../../eflow/interpreter.py)). The schema file is never read by code at run time.

## Provenance and evidence records

| Record | Current state | Target |
| --- | --- | --- |
| Provenance of generated code (ADR-205) | No generator exists. The planned codegen contract says generated code carries a header with the flow name, version and the SHA-256 of the source JSON ([`docs/dataflow-design.md`](../dataflow-design.md) "Codegen contract (target)") | Drafts are labelled unapproved; generated device code is a Z0 artifact and needs the same traceability as other build outputs (ADR-205 decision 1; organisation `architecture.md` §5.3) |
| Test evidence (ADR-208) | CI job logs only ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)); no receipt file, no uploaded artifact | Typed receipts per EC06 fields (ADR-208 decision 2) and a named evidence store (ADR-208 decision 7) |
| Determinism | Same flow and tick count give the same output; topological order breaks ties by sorted node id (`_topo_sort` in [`eflow/interpreter.py`](../../eflow/interpreter.py)); tested by `test_sensor_deterministic` and `test_topo_order_respects_edges` in [`tests/test_interpreter.py`](../../tests/test_interpreter.py) | Host simulation must match generated device behaviour ([`docs/dataflow-design.md`](../dataflow-design.md)); not verified, because no generator exists |
| Verdict provenance | The CLI verdict carries the input `path`; neither verdict carries a digest of the input, the eFlow version or a timestamp ([`eflow/cli.py`](../../eflow/cli.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)) | ADR-208 receipts bind results to exact inputs and tool version (EC06 minimum semantics) |
| Agent context provenance (EC14, V1019) | None | Fresh and provenanced context, approval bound to arguments, durable state (contract index EC14 minimum semantics) |
| Correlation IDs (register E03) | None | Correlation ID carried across event, task, policy and action outcome |

## Flow-matrix rows

The baseline flow matrix rows in which the design gives eFlow a role. "Role" follows the end-to-end flow authority table ("Workflow and agents": flow F13, flow F26, flow F28, flow F33) and the catalog clusters. Forbidden flows (flow F28 to flow F34) are listed as required controls in [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#forbidden-flows-to-deny).

| Flow | Source to destination | eFlow's role | Required authority or constraint | Negative acceptance | Status |
| --- | --- | --- | --- | --- | --- |
| flow F07 | Z2 workflowd to Z1 trustd (authorize) | Producer, if OD-9 selects eFlow | Task or agent identity and exact args or expected state | Deny changed args or revoked capability | not implemented |
| flow F08 | Z2 operator API or workflowd to Z2 deviced (request) | Producer, if OD-9 selects eFlow | Current decision and allowed operation | Reject unauthorized or expired request | not implemented |
| flow F12 | Z2 state or context to Z3 agent | Context fabric co-owner (with eDB and eSec); agent code arriving under EI20 is a consumer | Data scope, access check at retrieval, redaction | Cross-tenant, stale or revoked source denied | not implemented |
| flow F13 | Z3 agent or MCP adapter to Z2 workflowd (proposal) | Receiver as workflowd; producer as `eos-mcpd` co-owner | Task, tool schema, budgets and caller identity | Injection, undeclared tool, cancel or restart | not implemented; today's MCP tool returns a verdict, not a proposal |
| flow F17 | Z2 or Z1 authorized producer to Z1 auditd | Producer as a Z2 workflow unit | Correlation IDs, bounded redacted record | Deny deletion and unbounded log pressure | not implemented |
| flow F24 | Z5 CI to Z5 independent signer | Carrier: a component repository whose CI would hand candidates to release intake | Source digest, tests, role separation | Unapproved candidate rejected; no key export | not implemented (no release lane) |
| flow F26 | Z3 enterprise connector to Z2 workflowd | Receiver as workflowd | Specific user rights and connector consent, no device commands | Unapproved recipient, channel or data scope | not implemented |

Target data path (v10.2.1), from `diagrams/06-runtime.mmd` and the flow matrix. Nothing in this diagram exists in this repository today.

```mermaid
flowchart LR
  CTX["eDB governed context Z2"] -->|"flow F12"| AGT["Agent or MCP adapter Z3"]
  AGT -->|"flow F13 proposal"| WF["Durable workflow Z2 (eFlow if OD-9 A)"]
  ENT["Enterprise connector Z3"] -->|"flow F26"| WF
  WF -->|"flow F07 authorize"| TRUST["eos-trustd Z1"]
  TRUST -->|"scoped decision"| WF
  WF -->|"flow F08 request"| DEVD["eos-deviced Z2"]
  WF -->|"flow F17 audit"| AUD["eos-auditd Z1"]
```

## Current state

Data moves in one direction per invocation: flow document in, verdict (and for `run`, a sink log) out. There is no network I/O, no persistence and no cross-invocation state. The sensor node does not read hardware; it computes a sine wave from the tick number ([`eflow/interpreter.py`](../../eflow/interpreter.py)). Actuator nodes record values; they drive nothing. eFlow takes part in none of the flow-matrix rows above today.

## Target state (v10.2.1)

- **EC14 Agent and context** (producers eFlow, eVera, eDB and eSyncBridge-Agents; consumers eSec and gateway units): agent manifest, task budget and retrieval policy with version, owner, model, tools, access rights, fresh and provenanced context, approval bound to arguments and durable state (contract index). Backlog: EI14, with EI02, EI09 and EI20 listed on the contract row.
- **Agent tool path**: "MCP or typed local API; allowlisted schemas, provenance-filtered context, eFlow and eSec approval tied to actual arguments" (organisation `architecture.md` §5.2).
- **Operator path on the gateway**: `eos-apid` to workflow (eFlow, Z2, if OD-9 selects it) to eSec policy to `eos-deviced` to the device receiver (organisation `architecture.md` §5.1), carried by flow F07 and flow F08. Results use the EC17 statuses, and "outcome unknown" is reconciled, never blindly retried (organisation `architecture.md` §5.2).
- **Durable workflow data** (catalog cluster "Durable workflow"): event, operator or task in; scoped request or result out; approvals, idempotency, checkpoint and reconciliation. Task storage and outbox are planned in eDB (OD-9 evidence).
- **ADR-209 pipeline**: a flow that ends in an observation or event, so the EnviroSense sensor-to-event path can be authored in eFlow.

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-02: no EC14 artifact (agent manifest, task budget, retrieval policy) or schema in the repository | [`schema/`](../../schema/eflow-flow.schema.json) holds only the flow schema; contract index EC14 `current_schema_ref` is "none" | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-08: no node emits an observation or event record, so the ADR-209 sensor-to-event pipeline cannot be expressed | `REGISTRY` in [`eflow/interpreter.py`](../../eflow/interpreter.py); [`eflow/flows/`](../../eflow/flows/) end in `debug.console` and `actuator.gpio_led` | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-10: no typed test receipt and no named evidence store | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) has no artifact upload or receipt step; ADR-208 decisions 2 and 7 | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); related EI28 ([.github#61](https://github.com/embeddedos-org/.github/issues/61)) |
| EF-GAP-16: the flow document is shared with EoStudio by design but has no contract row | [`docs/dataflow-design.md`](../dataflow-design.md) goal 3; contract index rows EC01 to EC19 | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); EI29 ([embeddedos-stack#71](https://github.com/embeddedos-org/embeddedos-stack/issues/71)) |
| EF-GAP-01 (data view): none of flow F07, flow F08, flow F12, flow F13, flow F17 or flow F26 has a producing or receiving mechanism in this repository | [Flow-matrix rows](#flow-matrix-rows); no service under [`eflow/`](../../eflow/) | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)); OD-9 |
