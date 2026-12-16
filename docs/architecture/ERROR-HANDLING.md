# eFlow: Error handling

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Error model and codes

### Library

| Error | Raised by | Meaning | Source |
| --- | --- | --- | --- |
| `FlowError` (subclass of `ValueError`) | `load()`, `_check_params()`, `_parse_port()`, `_topo_sort()`, `run_flow()` | The flow is invalid: unsupported version, duplicate node id, unknown node type, unknown node or port in an edge, wrong port direction, type mismatch, input driven by more than one edge, input with no edge, parameter out of range, cycle (the message names the cycle path), or a tick count that is not a positive integer | [`eflow/interpreter.py`](../../eflow/interpreter.py) |
| `UserWarning` via `warnings.warn` | `_types_compatible()` | An edge touches an `any` port; "type safety is weakened". Not an error | [`eflow/interpreter.py`](../../eflow/interpreter.py) |

`FlowError` messages, in the order `load()` checks them (all from [`eflow/interpreter.py`](../../eflow/interpreter.py)). `load()` stops at the first error, so a flow with several semantic faults reports one.

| Check | Message template | Function | Test |
| --- | --- | --- | --- |
| Version | `unsupported flow version <v> (interpreter supports 1)` | `load` | `test_bad_version_rejected` |
| Duplicate id | `duplicate node id <id>` | `load` | `test_duplicate_id` |
| Unknown type | `node <id>: unknown type <type>` | `load` | `test_unknown_node_type` |
| `window` range | `node <id>: param 'window' must be an integer from 1 to 2147483647, got <v>` | `_check_params` | `test_bad_window_rejected_at_load` |
| `level`, `hysteresis` | `node <id>: param <key> must be a finite number, got <v>` | `_check_params` | `test_bad_threshold_params_rejected_at_load` |
| Port reference | `edge on edge: malformed port ref <ref>`; `edge on edge: unknown node <id>`; `edge on edge: node <id> has no <in or out> port <port>` | `_parse_port` | `test_unknown_node_in_edge`, `test_bad_port_direction` |
| Fan-in | `node <id>: input port <port> is driven by more than one edge (<from1> and <from2>)` | `load` | `test_input_driven_twice_rejected` |
| Port types | `edge <from> -> <to>: type mismatch (<src type> -> <dst type>)` | `load` | `test_type_mismatch_rejected` |
| Cycle | `flow has a cycle: a -> b -> a (dataflow graphs must be DAGs)` | `_topo_sort`, `_find_cycle` | `test_cycle_rejected_with_path`, `test_cycle_error_for_a_self_loop` |
| Undriven input | `node <id>: input port <port> has no incoming edge` | `load` | `test_unconnected_input_rejected` |
| Tick count | `ticks must be a positive integer, got <v>` | `run_flow` | `TestRunFlowTicksValidation` |

Tests named above are in [`tests/test_interpreter.py`](../../tests/test_interpreter.py) and [`tests/test_run_negative_ticks.py`](../../tests/test_run_negative_ticks.py). A last `FlowError` branch in `_Node.step` (`no step() for node type ...`) is marked `pragma: no cover`; it cannot be reached through `load()`, which admits only registered types.

Structural errors from `validate_structure` ([`eflow/cli.py`](../../eflow/cli.py)) are collected, not raised. Their texts include `flow document must be a JSON object`, `unexpected top-level keys: [...]`, `missing required key '<key>'`, `'flow' must be a non-empty string`, `'version' must be 1, got <v>`, `'nodes' must be a non-empty array`, `nodes[<i>]: unexpected keys [...]`, `nodes[<i>]: 'id' must be a non-empty string`, `nodes[<i>]: bad node type <type>`, `nodes[<i>]: 'params' must be an object`, `'edges' must be an array`, and `edges[<i>]: bad port ref <ref> (want '<node-id>:<port>')`.

### CLI

| Exit code | Constant | When | stdout |
| --- | --- | --- | --- |
| 0 | `EXIT_OK` | Valid (`validate`), or valid and run (`run`) | `{"ok": true, ...}` |
| 2 | `EXIT_INVALID` | File cannot be read (`cannot read file: <reason>`); bytes are not UTF-8 or not JSON (`invalid JSON: <detail>`); structural errors; semantic errors; a `FlowError` during `run`, which today means a `--ticks` value of 0 or less | `{"ok": false, "path": ..., "errors": [...], "warnings": [...]}` |
| 2 | (argparse) | Usage error, for example a missing subcommand or a non-integer `--ticks` | Nothing on stdout; usage message on stderr |

Source: [`eflow/cli.py`](../../eflow/cli.py). Human-readable notes go to stderr; the verdict always goes to stdout as one JSON object (module docstring). The stderr lines are `eflow validate: <path> INVALID (<n> error(s))`, `eflow validate: <path> valid with <n> warning(s)`, `eflow run: <path> INVALID (<n> error(s)); nothing executed` and `eflow run: <path> failed during execution: <error>`. The `FlowError` branch in `run_command` carries the comment `pragma: no cover - validate already gated`, but the non-positive tick tests in [`tests/test_run_negative_ticks.py`](../../tests/test_run_negative_ticks.py) reach it.

The direct entry `python -m eflow.interpreter` ([`eflow/interpreter.py`](../../eflow/interpreter.py), `main`) does not wrap errors: a `FlowError`, `OSError` or `json.JSONDecodeError` ends the process with a Python traceback and a non-zero exit status. CI uses this entry for the smoke runs ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)), so a failing smoke run fails the job.

### MCP server

| JSON-RPC code | When | Source |
| --- | --- | --- |
| -32700 | A line is not valid JSON | [`eflow/mcp_server.py`](../../eflow/mcp_server.py) `serve_forever` |
| -32600 | Not a JSON-RPC 2.0 object, or a batch (array) request | `handle_message`, `serve_forever` |
| -32601 | Unknown method, or unknown tool name in `tools/call` | `handle_message`, `_handle_tools_call` |
| -32602 | `tools/call` without `params.name`, or with non-object `arguments` | `_handle_tools_call` |
| (no reply) | A notification (a message without an `id` member) | `handle_message` |

A tool verdict with `ok: false` is returned as a normal `result`, because the call itself succeeded ([`eflow/mcp_server.py`](../../eflow/mcp_server.py) module docstring). The tool handler returns `{"ok": false, ...}` instead of raising for a missing or non-object `flow` argument ([`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)). These behaviours are tested in [`tests/test_mcp_server.py`](../../tests/test_mcp_server.py) and [`tests/test_mcp_tools.py`](../../tests/test_mcp_tools.py).

## Timeouts and retries

No code in [`eflow/`](../../eflow/) sets a timeout or retries. Each CLI invocation is bounded by the requested tick count; the MCP server loop ends when stdin closes. In CI, only the `changes` job sets `timeout-minutes: 5` ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)); other jobs use the GitHub Actions default.

## Pass, fail and not run

| Outcome | eFlow meaning today | ADR-208 rule |
| --- | --- | --- |
| Pass | `ok: true` and exit 0. Warnings do not change the result | A pass needs completed execution |
| Fail | `ok: false` and exit 2; for `run`, nothing executes when validation fails ([`eflow/cli.py`](../../eflow/cli.py) `run_command`; tested by `test_run_invalid_flow_executes_nothing` in [`tests/test_cli_run.py`](../../tests/test_cli_run.py)) | Fail is distinct from not run |
| Not run | A CI job skipped by the approval gate or by a path filter ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) `if:` conditions) | Skipped, unavailable, stale, incomplete and unexpected timeout are never a pass (ADR-208 decision 3) |
| Simulated | Every `run` is a host simulation; the sensor is a sine wave and actuators only log ([`eflow/interpreter.py`](../../eflow/interpreter.py)) | A host simulation is evidence for the simulation dimension only and is never borrowed for hardware (ADR-208 decision 1) |

ADR-208 also says a stub is never a pass. eFlow's simulated nodes are labelled as host simulation in code comments and in [`README.md`](../../README.md); no output of `run` claims a hardware result.

## Recovery and rollback

There is nothing to recover: no persistent state, no partial writes and no side effects outside stdout and stderr ([DATA-FLOW.md](DATA-FLOW.md#persistence)). A failed validation leaves the input untouched. The skill tells agents not to repair a failing flow by guessing ([`skills/eflow-validate/SKILL.md`](../../skills/eflow-validate/SKILL.md), "Discipline").

## Logging

No logging framework is used. The CLI writes one human-readable line to stderr per failure or warning summary ([`eflow/cli.py`](../../eflow/cli.py)). Interpreter warnings are captured by `validate_document()` with `warnings.catch_warnings(record=True)` and returned in the verdict's `warnings` list. The MCP server writes only JSON-RPC replies to stdout.

```mermaid
flowchart TD
  IN["Input: path or document"] --> R{"Readable, UTF-8 and JSON?"}
  R -->|"no"| E2A["ok false, exit 2 or JSON-RPC result ok false"]
  R -->|"yes"| S{"Structural errors?"}
  S -->|"yes"| E2B["ok false: structural error list"]
  S -->|"no"| L{"load() raises FlowError?"}
  L -->|"yes"| E2C["ok false: one semantic error"]
  L -->|"no"| OK["ok true, warnings listed"]
  OK -->|"run only"| RUN["run_flow, then ok true with log"]
```

## Current state

Errors are fail-closed and machine-readable on the CLI and MCP paths: every invalid or unreadable input yields `ok: false` with an error list, and `run` never executes an invalid flow ([`eflow/cli.py`](../../eflow/cli.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)). The structural layer reports all structural errors it finds; the semantic layer stops at the first `FlowError` ([`eflow/cli.py`](../../eflow/cli.py) `validate_document`). Error results are local shapes; they are not mapped to an organisation status contract.

## Target state (v10.2.1)

- **EC17 Status and error** (producer: all runtime components): application statuses received, authorized, accepted, executing, completed, rejected, expired, outcome_unknown; transport or tool exit is distinct from result (organisation `architecture.md` §5.2). Applies to eFlow when it executes requests on the gateway (OD-9).
- **No blind retry**: on reboot re-establish the epoch, read actual state, expire previous handles and reconcile ambiguous external actions; a restart never authorises command replay (organisation `architecture.md` §5.1 and §5.2).
- **Durable execution with unknown outcomes** for agent tasks (EI14 acceptance criteria; register AO02: "crash after an external action reconciles actual state, no blind replay"; I14: "no duplicate physical action").
- **Failure behaviour named in the register for eFlow-owned services** (all `planned_unverified`): alert suppression, acknowledgment, escalation and delivery failure without control dependency (E05); duplicate and loop avoidance and external outage handling for notifications (K08); timeout, cancel and approved fallback for cloud model routing (V1018); bounded cancellation and deadlines for background tasks (G11). None has code in [`eflow/`](../../eflow/) (EF-GAP-19).
- **Typed evidence**: test results recorded as EC06 receipts with pass, fail, blocked, not run, unsupported and cancelled kept apart (ADR-208 decision 2).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-11: verdict shape and exit codes are local and not mapped to EC17 statuses | [`eflow/cli.py`](../../eflow/cli.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py); contract index EC17 | OD-9; EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-10: CI results exist only as job logs, not as typed receipts | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml); ADR-208 decision 2 | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); related EI28 ([.github#61](https://github.com/embeddedos-org/.github/issues/61)) |
| EF-GAP-01: no durable-task error model (checkpoints, cancellation, unknown outcome) | No such code in [`eflow/`](../../eflow/); EI14 acceptance criteria | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
