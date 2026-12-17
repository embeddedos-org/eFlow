# eFlow: Component design

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Component table

Owner column: [`.github/CODEOWNERS`](../../.github/CODEOWNERS) assigns an owner only to `/.github/workflows/`. No other path has a named owner, so "eFlow maintainers (unnamed)" is written where CODEOWNERS is silent.

The table lists every top-level subsystem found with `git ls-files` at `1a40d20` (45 tracked files). The Python package `eflow/` holds four independent modules, so it is split one level deeper. Each row has its own subsection under [Subsystems](#subsystems).

| Component | Path | Responsibility | Owner |
| --- | --- | --- | --- |
| Interpreter and semantic validator | [`eflow/interpreter.py`](../../eflow/interpreter.py) | Node registry, semantic load, topological order, tick runner, direct-run entry | eFlow maintainers (unnamed) |
| Structural validator and CLI | [`eflow/cli.py`](../../eflow/cli.py), [`eflow/__main__.py`](../../eflow/__main__.py) | Schema rules without `jsonschema`, two-layer `validate_document()`, `validate` and `run` subcommands | eFlow maintainers (unnamed) |
| MCP server | [`eflow/mcp_server.py`](../../eflow/mcp_server.py) | Newline-delimited JSON-RPC 2.0 over stdio | eFlow maintainers (unnamed) |
| MCP tool | [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) | `eflow_validate` definition and handler | eFlow maintainers (unnamed) |
| Package metadata | [`eflow/__init__.py`](../../eflow/__init__.py) | `__version__ = "0.1.0"` and the package docstring | eFlow maintainers (unnamed) |
| Example flows | [`eflow/flows/`](../../eflow/flows/) | `temp_monitor.json`, `fan_control.json` | eFlow maintainers (unnamed) |
| Flow schema | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) | JSON Schema (draft-07) for flow documents | eFlow maintainers (unnamed) |
| MCP registry manifest | [`server.json`](../../server.json) | Registry name, description, version, repository | eFlow maintainers (unnamed) |
| Agent skill | [`skills/eflow-validate/`](../../skills/eflow-validate/SKILL.md) | Validate-before-run discipline and flow-format reference | eFlow maintainers (unnamed) |
| Test suite | [`tests/`](../../tests/) | 7 pytest modules, 82 collected tests | eFlow maintainers (unnamed) |
| CI and repository governance | [`.github/`](../../.github/workflows/ci.yml) | Two allowlisted workflows, CODEOWNERS, pull request template | Workflow files: owner listed in CODEOWNERS |
| Design notes and wiki sources | [`docs/`](../dataflow-design.md) | Dataflow design, one review note, six wiki pages, this architecture set | eFlow maintainers (unnamed) |
| Repository guides | [`README.md`](../../README.md), [`AGENTS.md`](../../AGENTS.md), [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt), [`LICENSE`](../../LICENSE) | Human and agent orientation, licence | eFlow maintainers (unnamed) |

## Public interfaces

| Interface | Shape | Defined in |
| --- | --- | --- |
| CLI `validate` | `python -m eflow validate <flow.json>`; JSON verdict on stdout; exit 0 valid, 2 invalid or unreadable | [`eflow/cli.py`](../../eflow/cli.py) `validate_command` |
| CLI `run` | `python -m eflow run <flow.json> [--ticks N]` (default 20); validates first, executes only a valid flow, emits `{"ok", "path", "flow", "ticks", "warnings", "log"}` | [`eflow/cli.py`](../../eflow/cli.py) `run_command` |
| Direct interpreter run | `python -m eflow.interpreter <flow.json> [--ticks N]`; prints `== <sink> (<n> samples) ==` and the last five entries per sink | [`eflow/interpreter.py`](../../eflow/interpreter.py) `main` |
| MCP server | `python -m eflow.mcp_server`; `PROTOCOL_VERSION = "2026-07-28"`; `SERVER_NAME = "eflow-mcp"`; `SERVER_VERSION = "0.1.0"` | [`eflow/mcp_server.py`](../../eflow/mcp_server.py) |
| MCP tool `eflow_validate` | Input `{"flow": <object>}` (the document, never a path); result text is the CLI verdict shape without `path` | [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) |
| Python library | `load(flow)`, `tick(nodes, edges, order, tick_no, log)`, `run_flow(flow, ticks=20)`, `FlowError`, `REGISTRY`, `NodeSpec`, `FLOW_VERSION`; `validate_structure(flow)`, `validate_document(flow)`, `EXIT_OK`, `EXIT_INVALID`; `handle_message(msg)`, `McpServer`; `TOOL_DEFINITION`, `eflow_validate(arguments)` | [`eflow/interpreter.py`](../../eflow/interpreter.py), [`eflow/cli.py`](../../eflow/cli.py), [`eflow/mcp_server.py`](../../eflow/mcp_server.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) |
| Flow document | `flow`, `version` (1), `nodes[]` (`id`, `type`, optional `params`), `edges[]` (`from`, `to` as `<node-id>:<port>`) | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) |

There is no installed console script: no `pyproject.toml` or `setup.py` exists, so every entry is `python -m ...` from a checkout ([`README.md`](../../README.md)).

### Node registry (current)

| Type | Inputs | Outputs | Parameters read by `step` | Host behaviour |
| --- | --- | --- | --- | --- |
| `sensor.tmp117` | none | `out: float` | none (`addr`, `rate_hz` are accepted but unused) | `25.0 + 5.0 * sin(tick * 0.5)` (simulated) |
| `filter.moving_avg` | `in: float` | `out: float` | `window`, integer 1 to 2^31-1, default 8 | Mean of a `deque(maxlen=window)` |
| `logic.threshold` | `in: float` | `out: bool` | `level` (default 25.0), `hysteresis` (default 1.0), finite numbers | Latches `True` above `level + hysteresis/2`, `False` below `level - hysteresis/2` |
| `actuator.pwm_fan` | `duty: float` | none | `pin` | Appends `(pin, duty)` to the `pwm_fan` log |
| `actuator.gpio_led` | `on: bool` | none | `pin` | Appends `(pin, on)` to the `gpio_led` log |
| `debug.console` | `in: any` | none | none | Appends the value to the `console` log |

Source: `REGISTRY` (lines 52 to 61), `_check_params` and `_Node.step` in [`eflow/interpreter.py`](../../eflow/interpreter.py). The design names a `net` domain ([`docs/dataflow-design.md`](../dataflow-design.md)); no `net.*` node type is registered. The design lists `freq_hz` for `actuator.pwm_fan`; the host `step` does not read it.

## Component diagram

```mermaid
flowchart TB
  MAIN["eflow/__main__.py"] --> CLI["eflow/cli.py: validate_structure, validate_document, run_command"]
  SRV["eflow/mcp_server.py: handle_message, McpServer"] --> TOOL["eflow/mcp_tools.py: eflow_validate"]
  TOOL --> VD["cli.validate_document"]
  CLI --> VD
  VD --> INT["eflow/interpreter.py: load"]
  CLI -->|"run only"| RUN["interpreter.run_flow, tick"]
  INT --> REG["REGISTRY: six node types"]
  RUN --> INT
  SCHEMA["schema/eflow-flow.schema.json"] -.->|"rules mirrored by"| CLI
  FLOWS["eflow/flows/*.json"] -.->|"inputs"| CLI
  TESTS["tests/*.py"] --> CLI
  TESTS --> INT
  TESTS --> SRV
  TESTS -.->|"reads"| SKILL["skills/eflow-validate/SKILL.md"]
  SJ["server.json"] -.->|"version must match"| INIT["eflow/__init__.py"]
```

The MCP path reaches only `validate_document()`; `run_command` and `run_flow` are not imported by [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) or [`eflow/mcp_server.py`](../../eflow/mcp_server.py).

## Subsystems

### Interpreter and semantic validator

- **Path:** [`eflow/interpreter.py`](../../eflow/interpreter.py) (331 lines).
- **Responsibility:** the graph model of [`docs/dataflow-design.md`](../dataflow-design.md): semantic validation at load, deterministic topological ordering and tick-by-tick host simulation.
- **Public interface:** `FLOW_VERSION = 1`; `FlowError(ValueError)`; `NodeSpec` (`ntype`, `inputs`, `outputs`); `REGISTRY: Dict[str, NodeSpec]`; `load(flow)` returns `(nodes, edges, order)` with edges as `(src_id, src_port, dst_id, dst_port)`; `tick(nodes, edges, order, tick_no, log)` returns the port values of one tick; `run_flow(flow, ticks=20)` returns the sink log; `main(argv)` for `python -m eflow.interpreter`.
- **Internal structure:**
  - `_types_compatible(src, dst)`: equal types pass; `int` and `float` pass both ways (`_NUMERIC`); any edge touching `any` passes with a `UserWarning`; everything else fails.
  - `_is_number(value)`: rejects `bool`, non-numbers, non-finite values and integers too large for a float.
  - `_check_params(node_id, ntype, params)`: range checks for `filter.moving_avg` `window` (1 to `_MAX_WINDOW = 2**31 - 1`) and `logic.threshold` `level` and `hysteresis`, called from `_Node.__init__`, so bad parameters fail at load, not mid-tick.
  - `_Node`: one live instance per node, holding `params`, a `deque` window and a `_last_bool` latch; `step(inputs, tick, log)` dispatches on the node type with an `if` chain.
  - `_parse_port(ref, node_id, nodes, direction)`: splits `<node-id>:<port>` on the first colon and checks node, port and direction.
  - `_topo_sort(nodes, edges)`: Kahn's algorithm with the ready list kept sorted, so ties break by node id and the order is deterministic; `_find_cycle(deps)` walks the unplaced remainder backwards and returns one closed cycle starting at its smallest id.
  - `Port` is a declared dataclass that no code in the package references.
- **Dependencies:** standard library only (`json`, `math`, `sys`, `warnings`, `collections.deque`, `dataclasses`, `typing`; `argparse` inside `main`).
- **Tests:** [`tests/test_interpreter.py`](../../tests/test_interpreter.py) (38 tests in classes `TestLoad`, `TestNodes`, `TestParams`, `TestTick`), [`tests/test_run_negative_ticks.py`](../../tests/test_run_negative_ticks.py) (5), and the load checks in [`tests/test_flow_schema.py`](../../tests/test_flow_schema.py).

```mermaid
flowchart TD
  IN["flow dict"] --> VER{"version == FLOW_VERSION?"}
  VER -->|"no"| ERR["raise FlowError"]
  VER -->|"yes"| NODES["for each node: duplicate id? type in REGISTRY? _Node runs _check_params"]
  NODES -->|"fails"| ERR
  NODES --> EDGES["for each edge: _parse_port from and to; input already driven? _types_compatible"]
  EDGES -->|"fails"| ERR
  EDGES --> TOPO["_topo_sort: Kahn, sorted ready list"]
  TOPO -->|"nodes left over"| CYC["_find_cycle, raise FlowError with path"]
  TOPO --> DRIVEN{"every input port driven?"}
  DRIVEN -->|"no"| ERR
  DRIVEN -->|"yes"| OUT["return nodes, edges, order"]
  OUT --> RUN["run_flow: tick once per tick number"]
  RUN --> LOG["sink log dict"]
```

### Structural validator and CLI

- **Path:** [`eflow/cli.py`](../../eflow/cli.py) (257 lines) and [`eflow/__main__.py`](../../eflow/__main__.py) (4 lines, `raise SystemExit(main())`).
- **Responsibility:** the agent-facing validate-before-run contract described in the module docstring: one JSON verdict on stdout, human notes on stderr, exit 0 or 2.
- **Public interface:** `validate_structure(flow) -> List[str]`; `validate_document(flow) -> (errors, warnings, nnodes, nedges)`; `validate_command(path) -> int`; `run_command(path, ticks=20) -> int`; `main(argv)`; `EXIT_OK = 0`, `EXIT_INVALID = 2`.
- **Internal structure:**
  - `validate_structure` re-implements the schema without the `jsonschema` package, using `_FLOW_KEYS`, `_NODE_KEYS`, `_EDGE_KEYS` and the regular expressions `_NODE_TYPE_RE` (`^[a-z]+\.[a-z0-9_]+$`) and `_PORT_REF_RE` (`^[^:]+:[^:]+$`). It collects every structural error instead of stopping at the first.
  - `validate_document` runs the structural layer, and only if it is clean runs `interpreter.load()` inside `warnings.catch_warnings(record=True)`, so interpreter warnings become the verdict's `warnings` list. A `FlowError` becomes a one-item error list.
  - `_read_flow(path, verb)` and `validate_command` read bytes, decode UTF-8 and parse JSON; `OSError`, `UnicodeDecodeError` and `json.JSONDecodeError` each become an `ok: false` verdict.
  - `_emit(payload)` prints `json.dumps(payload, indent=2)`.
  - `main` builds an `argparse` parser with required subcommands `validate` and `run` (`--ticks`, `type=int`, default 20).
- **Dependencies:** standard library (`argparse`, `json`, `re`, `sys`, `warnings`, `pathlib`, `typing`) and `eflow.interpreter` (`FLOW_VERSION`, `FlowError`, `load`, `run_flow`).
- **Tests:** [`tests/test_cli_validate.py`](../../tests/test_cli_validate.py) (11, including a `subprocess` run of `python -m eflow`), [`tests/test_cli_run.py`](../../tests/test_cli_run.py) (5), [`tests/test_run_negative_ticks.py`](../../tests/test_run_negative_ticks.py) class `TestCliTicksValidation` (2).

```mermaid
flowchart LR
  ARGV["argv"] --> MAIN["cli.main: argparse"]
  MAIN -->|"validate"| VC["validate_command"]
  MAIN -->|"run"| RC["run_command"]
  VC --> READ["read_bytes, decode UTF-8, json.loads"]
  RC --> RF["_read_flow"]
  RF --> READ
  READ -->|"OSError or decode error"| BAD["_emit ok false, return 2"]
  READ --> VD["validate_document"]
  VD --> VS["validate_structure"]
  VS -->|"clean"| LD["interpreter.load in catch_warnings"]
  VD -->|"errors"| BAD
  VD -->|"validate, ok"| GOOD["_emit ok true, return 0"]
  VD -->|"run, ok"| EXEC["interpreter.run_flow"]
  EXEC -->|"FlowError"| BAD
  EXEC --> GOODRUN["_emit ok true with log, return 0"]
```

### MCP server

- **Path:** [`eflow/mcp_server.py`](../../eflow/mcp_server.py) (145 lines).
- **Responsibility:** serve the one eFlow tool over newline-delimited JSON-RPC 2.0 on stdin and stdout, following "the EoSim server idiom" named in its docstring.
- **Public interface:** `handle_message(msg) -> Optional[dict]`; `McpServer(stdin=None, stdout=None)` with `serve_forever()`; `main()`; constants `PROTOCOL_VERSION`, `SERVER_NAME`, `SERVER_VERSION`.
- **Internal structure:** `serve_forever` strips each line, skips blank lines, answers a parse failure with -32700 and a JSON array with -32600, and passes objects to `handle_message`. `handle_message` checks `jsonrpc == "2.0"`, returns `None` for a message without an `id` member (a notification; `"id": null` is answered), and dispatches `initialize`, `tools/list`, `tools/call` and `ping`. `_handle_tools_call` checks `params.name`, requires `arguments` to be an object, rejects any tool name other than `TOOL_DEFINITION["name"]` with -32601, and wraps the tool verdict as `{"content": [{"type": "text", "text": <verdict JSON>}]}`. `_write` flushes after each reply.
- **Dependencies:** standard library (`json`, `sys`, `typing`) and `eflow.mcp_tools` (`TOOL_DEFINITION`, `eflow_validate`). No MCP SDK.
- **Tests:** [`tests/test_mcp_server.py`](../../tests/test_mcp_server.py) (11, including a `StringIO` round trip through `McpServer`).

```mermaid
flowchart TD
  LINE["stdin line"] --> STRIP{"blank?"}
  STRIP -->|"yes"| SKIP["skip"]
  STRIP -->|"no"| PARSE{"json.loads ok?"}
  PARSE -->|"no"| E32700["error -32700"]
  PARSE -->|"array"| E32600B["error -32600 batch"]
  PARSE -->|"object"| HM["handle_message"]
  HM --> JR{"jsonrpc is 2.0?"}
  JR -->|"no"| E32600["error -32600"]
  JR -->|"yes"| ID{"has id member?"}
  ID -->|"no"| NONE["no reply"]
  ID -->|"yes"| M{"method"}
  M -->|"initialize"| INIT["protocolVersion, capabilities.tools, serverInfo"]
  M -->|"tools/list"| LIST["tools: TOOL_DEFINITION"]
  M -->|"ping"| PING["empty result"]
  M -->|"tools/call"| CALL["_handle_tools_call: -32602, -32601 or verdict"]
  M -->|"other"| E32601["error -32601"]
```

### MCP tool

- **Path:** [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) (65 lines).
- **Responsibility:** expose `validate_document()` as the MCP tool `eflow_validate` so "an Agent-fabric gateway can offer it alongside the org's other servers" (module docstring).
- **Public interface:** `TOOL_DEFINITION` (`name`, `description`, `inputSchema` requiring an object `flow`, `annotations: {"readOnlyHint": true}`); `eflow_validate(arguments) -> dict`.
- **Internal structure:** two guard branches return `ok: false` for a missing `flow` key and for a non-object `flow`; otherwise the handler calls `validate_document` and returns `{ok, errors, warnings}` or `{ok, flow, nodes, edges, warnings}`. The handler never raises and never executes.
- **Dependencies:** `eflow.cli.validate_document` only.
- **Tests:** [`tests/test_mcp_tools.py`](../../tests/test_mcp_tools.py) (5); `test_skill_quotes_the_non_object_error` checks that [`skills/eflow-validate/SKILL.md`](../../skills/eflow-validate/SKILL.md) quotes the handler's real error string.

### Package metadata

- **Path:** [`eflow/__init__.py`](../../eflow/__init__.py) (9 lines).
- **Responsibility:** package marker, `__version__ = "0.1.0"`, and a docstring that says the interpreter "never ships to the device".
- **Public interface:** `eflow.__version__`.
- **Dependencies and tests:** none; CI's `server-json` job is triggered when this file changes ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), job `changes`), but it compares `server.json` with a literal in `ci.yml`, not with this file.

### Example flows

- **Path:** [`eflow/flows/temp_monitor.json`](../../eflow/flows/temp_monitor.json) (`temp-monitor`: `sensor.tmp117` to `filter.moving_avg` to `debug.console`) and [`eflow/flows/fan_control.json`](../../eflow/flows/fan_control.json) (`fan-control`: the same chain plus `logic.threshold` with `level` 27.0 and `actuator.gpio_led` on pin `PC13`). Both are single-line JSON files.
- **Responsibility:** reference inputs for the CLI, CI smoke runs and tests. `fan_control.json` uses no `actuator.pwm_fan` node despite its name.
- **Tests:** loaded by [`tests/test_flow_schema.py`](../../tests/test_flow_schema.py), [`tests/test_interpreter.py`](../../tests/test_interpreter.py), the CLI and MCP tests, and the `test` job smoke step in [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml).

### Flow schema

- **Path:** [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) (76 lines), `$id` `https://www.embeddedos.org/schema/eflow-flow.schema.json`, draft-07.
- **Responsibility:** the documented shape of a flow: `additionalProperties: false` at every level, `version` `const` 1, `nodes` `minItems` 1, node `type` pattern `^[a-z]+\.[a-z0-9_]+$`, edge pattern `^[^:]+:[^:]+$`.
- **Public interface:** the schema file; nothing loads it at run time.
- **Internal structure and dependencies:** the same rules exist three times: in this file, in `validate_structure` ([`eflow/cli.py`](../../eflow/cli.py)) and in `check_structure` ([`tests/test_flow_schema.py`](../../tests/test_flow_schema.py)). The copies already differ in one place: `validate_structure` rejects a boolean `version`, while `interpreter.load()` compares `flow.get("version") != FLOW_VERSION`, which a boolean `true` passes in Python; this is open as [eFlow#26](https://github.com/embeddedos-org/eFlow/issues/26). No test validates a document against the schema file itself; `test_schema_file_is_valid_json` checks only that it parses, its `title` and the `version` const.
- **Tests:** [`tests/test_flow_schema.py`](../../tests/test_flow_schema.py) (7).

### MCP registry manifest

- **Path:** [`server.json`](../../server.json) (9 lines).
- **Responsibility:** registry metadata: `name` `io.github.embeddedos-org/eflow`, `description`, `version` `0.1.0`, `repository`.
- **Tests:** the organisation `reusable-server-json.yml` (called from [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `server-json`) checks that the file parses, that the four fields exist, and that `version` equals `expected_version: "0.1.0"`.

### Agent skill

- **Path:** [`skills/eflow-validate/SKILL.md`](../../skills/eflow-validate/SKILL.md) and [`skills/eflow-validate/references/flow-format.md`](../../skills/eflow-validate/references/flow-format.md).
- **Responsibility:** tells agents to validate before running or emitting a flow, to fail closed, to parse stdout and not stderr, and how to call `eflow_validate`; the reference restates the schema and the `load()` rules.
- **Public interface:** skill front matter `name: eflow-validate`; [`llms.txt`](../../llms.txt) calls it "EoStudio skills-catalog format".
- **Tests:** one string check in [`tests/test_mcp_tools.py`](../../tests/test_mcp_tools.py).

### Test suite

- **Path:** [`tests/`](../../tests/) (7 modules, 842 lines).
- **Responsibility:** unit, CLI, schema and MCP framing tests. No integration test with another repository.
- **Structure:** module-to-subsystem map:

| Module | Tests collected | Subsystem under test |
| --- | --- | --- |
| [`tests/test_interpreter.py`](../../tests/test_interpreter.py) | 38 | Interpreter: load rules, node behaviour, parameter checks, `tick` |
| [`tests/test_cli_validate.py`](../../tests/test_cli_validate.py) | 11 | CLI `validate`, `python -m eflow` entry |
| [`tests/test_mcp_server.py`](../../tests/test_mcp_server.py) | 11 | MCP framing and error codes |
| [`tests/test_flow_schema.py`](../../tests/test_flow_schema.py) | 7 | Schema file, example flows |
| [`tests/test_cli_run.py`](../../tests/test_cli_run.py) | 5 | CLI `run` gating |
| [`tests/test_mcp_tools.py`](../../tests/test_mcp_tools.py) | 5 | Tool definition and handler; skill text |
| [`tests/test_run_negative_ticks.py`](../../tests/test_run_negative_ticks.py) | 5 | Tick-count checks in `run_flow` and the CLI |

- **Dependencies:** pytest (unpinned). Counts come from `python -m pytest tests/ --collect-only -q` on Python 3.12 with pytest 9.2.0 at `1a40d20`; the same run reported 82 passed. This is an observation, not a coverage claim.

### CI and repository governance

- **Path:** [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml), [`.github/CODEOWNERS`](../../.github/CODEOWNERS), [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md).
- **Responsibility:** approval-gated tests, the `server.json` check, the workflow allowlist guard and the linked-issue policy. Jobs are described in [EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow).
- **Dependencies:** organisation reusable workflows and GitHub actions, with pins in [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#build-and-runtime-dependencies).

### Design notes and wiki sources

- **Path:** [`docs/dataflow-design.md`](../dataflow-design.md), [`docs/review-note-2026-10-07.md`](../review-note-2026-10-07.md), [`docs/wiki/`](../wiki/Home.md) (`Home.md`, `Getting-Started.md`, `Development.md`, `Security.md`, `FAQ.md`, `_Sidebar.md`), and this directory.
- **Responsibility:** the graph model, port types, seed registry, interpreter sketch and target codegen contract (dataflow design); a dated pull request review; source copies of the published wiki, generated from `master` at `536045f3c983` (each wiki page says so).
- **Reconciliation:** see [README.md](README.md#in-repository-design-documents-and-local-adrs).

### Repository guides

- **Path:** [`README.md`](../../README.md), [`AGENTS.md`](../../AGENTS.md), [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt) (the dataflow design and review note concatenated), [`LICENSE`](../../LICENSE) (MIT).
- **Responsibility:** status, quick start, layout, contribution rules and agent guidance. [`AGENTS.md`](../../AGENTS.md) forbids new workflow files and lists the allowlist.

## Extension points

| Extension | How it is done today | Constraint |
| --- | --- | --- |
| New node type | Add a `NodeSpec` to `REGISTRY` and a branch in `_Node.step` ([`eflow/interpreter.py`](../../eflow/interpreter.py)); add parameter checks to `_check_params` if the step reads parameters | New domains need an eFlow maintainer's sign-off ([`docs/dataflow-design.md`](../dataflow-design.md)); the skill says new node types are reviewed changes ([`skills/eflow-validate/SKILL.md`](../../skills/eflow-validate/SKILL.md), "Pin the interpreter") |
| New port type | Edit `_types_compatible` and `_NUMERIC` | v1 types are `float`, `int`, `bool`, `string`, `bytes`, `any` |
| New flow version | Change `FLOW_VERSION`, the schema `version` const and the test copy in `check_structure` together | Migration is open question 2 in [`docs/dataflow-design.md`](../dataflow-design.md) |
| New MCP tool | Add a definition and handler beside [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) and dispatch it in `_handle_tools_call` | Today the server lists exactly one tool |
| Code generation backend | Not present | Planned contract in [`docs/dataflow-design.md`](../dataflow-design.md) "Codegen contract (target)" |

## Current state

The repository is a single Python package with no plug-in mechanism: node types, port types and MCP tools are extended by editing source. Validation is shared: the CLI and the MCP tool both call `validate_document()` ([`eflow/cli.py`](../../eflow/cli.py)), so they give the same verdict for the same document. The interpreter keeps cross-tick state only where a node declares it (moving-average window, threshold latch) in `_Node` ([`eflow/interpreter.py`](../../eflow/interpreter.py)). All 13 subsystems in the component table are described above.

## Target state (v10.2.1)

| Target component | Source | Notes |
| --- | --- | --- |
| Durable task executor (task ID, checkpoints, cancellation, unknown-result reconciliation) | organisation `architecture.md` §5.4 "Agents"; register I14, K09, AO02; catalog cluster "Durable workflow"; OD-9; EI14 | Only if OD-9 selects eFlow. Must stay separate from ebuild task execution (organisation `architecture.md` §5.3) |
| Agent registry and inherited budgets | register AO01, AO04, J10; EC14 | Agent manifest and task budget artifacts, shared with eAI, eVera and eDB |
| EC14 artifacts: agent manifest, task budget, retrieval policy | contract index EC14; EI14 | Producers in the contract index: eFlow, eVera, eDB, eSyncBridge-Agents |
| Agent code moved from eAI | EI20; ADR-207 decision 4 | Lands with Z3 admission rules (EI14) |
| MCP adapter, `eos-mcpd` | organisation `architecture.md` gateway unit table; register AO07; EI14 | Owner "eFlow / eSec", Z3 boundary |
| Context fabric share | register V1019; catalog cluster "Context fabric"; organisation `architecture.md` §5.4 | With eDB and eSec |
| Alert, incident, notification and trace correlation shares | register E03, E05, E10, K08 | No backlog item or architecture row carries these for eFlow (see Gaps) |
| Target code generator emitting the `ebuild new` project shape | [`docs/dataflow-design.md`](../dataflow-design.md); organisation `architecture.md` §5.3 (Z0 artifact) | No catalog cluster, register entry or backlog item names it |

```mermaid
flowchart LR
  subgraph TODAY["Today (host only)"]
    V["Validator"] --> S["Tick simulator"]
    V --> M["MCP eflow_validate"]
  end
  subgraph TARGET["Target (v10.2.1), not built"]
    W["Durable workflow Z2 (OD-9): I14, K09, AO02"]
    A["Agent code from eAI, Z3 (EI20): AO01, AO04, J10"]
    MC["eos-mcpd Z3 boundary: AO07"]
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
| EF-GAP-17: the flow-document schema rules exist in three copies (schema file, `validate_structure`, the test helper `check_structure`) and no test checks a document against the schema file, so the documented contract and the enforced one can drift | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json); [`eflow/cli.py`](../../eflow/cli.py) `validate_structure`; [`tests/test_flow_schema.py`](../../tests/test_flow_schema.py) `check_structure` | tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-18: eFlow's implemented subsystems (flow format, validator, host simulator, MCP validate tool) and its planned device code generator have no component catalog cluster, no capability register entry and no node in the build DAG (diagram 05) | component catalog clusters "Context fabric", "Durable workflow", "Agent/MCP" are the only eFlow rows; no register entry names dataflow authoring or code generation; `diagrams/05-build-dag.mmd` | tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-19: register entries E03, E05, E10, K08, V1018 and AO06 name eFlow as owner or co-owner, but the organisation `architecture.md` eFlow ownership row, the adoption map row and the EI14 acceptance criteria do not carry them, and no code exists for them | capability register; organisation `architecture.md` §2 eFlow row; adoption map eFlow row; backlog EI14; no such module in [`eflow/`](../../eflow/) | tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
