# eFlow: Execution flow

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Entry points

| Entry point | Command | Code | Executes a flow? |
| --- | --- | --- | --- |
| CLI validate | `python -m eflow validate <flow.json>` | [`eflow/__main__.py`](../../eflow/__main__.py) to `main()` and `validate_command()` in [`eflow/cli.py`](../../eflow/cli.py) | No |
| CLI run | `python -m eflow run <flow.json> [--ticks N]` | `run_command()` in [`eflow/cli.py`](../../eflow/cli.py) | Yes, only after both validation layers pass |
| Direct interpreter | `python -m eflow.interpreter <flow.json> [--ticks N]` | `main()` in [`eflow/interpreter.py`](../../eflow/interpreter.py) | Yes; runs the semantic layer inside `load()` and then ticks; prints a text summary |
| MCP server | `python -m eflow.mcp_server` | `McpServer.serve_forever()` in [`eflow/mcp_server.py`](../../eflow/mcp_server.py) | No; the only tool validates |
| Library | `from eflow.interpreter import load, run_flow`; `from eflow.cli import validate_document` | [`eflow/interpreter.py`](../../eflow/interpreter.py), [`eflow/cli.py`](../../eflow/cli.py) | `run_flow` does |

There is no boot path, service unit or daemon. Nothing runs on a device ([`README.md`](../../README.md)).

## Main sequences

### Validate-before-run (`python -m eflow run`)

```mermaid
sequenceDiagram
  participant U as Caller
  participant C as cli.run_command
  participant V as cli.validate_document
  participant I as interpreter
  U->>C: run flow.json --ticks N
  C->>C: read bytes, decode UTF-8, parse JSON
  alt unreadable or not JSON
    C-->>U: stdout ok false, exit 2
  else parsed
    C->>V: validate_document(flow)
    V->>V: validate_structure (schema rules)
    V->>I: load(flow) (semantic rules)
    alt errors
      V-->>C: errors, warnings
      C-->>U: stdout ok false, nothing executed, exit 2
    else valid
      C->>I: run_flow(flow, ticks)
      I->>I: load, then tick 0 to N-1 in topological order
      I-->>C: sink log
      C-->>U: stdout ok true with log, exit 0
    end
  end
```

### MCP tool call

```mermaid
sequenceDiagram
  participant M as MCP client
  participant S as McpServer
  participant H as handle_message
  participant T as mcp_tools.eflow_validate
  M->>S: initialize (one JSON line)
  S->>H: dispatch
  H-->>M: protocolVersion, capabilities.tools, serverInfo
  M->>S: notifications/initialized (no id)
  S->>H: dispatch
  Note over H: no reply for a notification
  M->>S: tools/call name eflow_validate, arguments.flow
  S->>H: dispatch
  H->>T: eflow_validate(arguments)
  T-->>H: verdict ok, errors, warnings
  H-->>M: result.content[0].text = verdict JSON
```

## Build, test and release flow

The repository has two workflow files, both on the organisation allowlist named in [`AGENTS.md`](../../AGENTS.md).

```mermaid
flowchart TB
  EV["push to master or main, pull_request, pull_request_review, workflow_dispatch"] --> APP["approval: reusable-approval-gate"]
  EV --> WG["workflow-guard: reusable-workflow-guard"]
  APP -->|"approved"| CH["changes: path filter"]
  APP -->|"approved"| TEST["test: Python 3.10, 3.11, 3.12"]
  TEST --> PYT["python -m pytest tests/ -v --tb=short"]
  TEST --> SMOKE["python -m eflow.interpreter on both example flows, --ticks 5"]
  CH -->|"server.json, eflow/__init__.py or ci.yml changed"| SJ["server-json: reusable-server-json, expected_version 0.1.0"]
  PR["pull_request opened, edited, reopened, synchronize"] --> POL["pr-policy.yml: linked-issue policy"]
```

| Stage | Where | What it does | Evidence |
| --- | --- | --- | --- |
| Approval gate | `ci.yml` job `approval` | On pull requests, CI/CD jobs wait for an approving review; pushes and manual runs are not gated | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) header comment |
| Workflow guard | `ci.yml` job `workflow-guard` | Fails if `.github/workflows/` holds a file outside the allowlist | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) |
| Tests | `ci.yml` job `test` | pytest suite and smoke runs of both example flows | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) |
| Manifest check | `ci.yml` job `server-json` | Validates [`server.json`](../../server.json) against `expected_version` | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) |
| Linked-issue policy | `pr-policy.yml` job `policy` | Requires a closing keyword to a same-repository issue | [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml), [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md) |
| Release | none | No `release.yml`, no tags | `.github/workflows/` contents at `1a40d20` |

Observed results, recorded for orientation only (they are not ADR-208 receipts): the GitHub Actions `CI` run for the push of `1a40d20` to `master` concluded "success" (checked with `gh run list` on 2026-12-15); a local run of `python -m pytest tests/` on Python 3.12 at `1a40d20` reported 82 passed. This set makes no test-coverage claim.

## Place in the end-to-end flow

| Stage (end-to-end flow) | What the design says about eFlow | Current state |
| --- | --- | --- |
| Stage 5 (Verification) and stage 7 (Release) | Evidence runs only in allowlisted workflows; tool releases use one tag-triggered `release.yml` (minimum path, "Independent tool or component") | Tests run in `ci.yml`; no release lane |
| Stage 9 (Deploy: device and gateway profiles) | EC14 agent and context applies to optional profiles only; gate G9 carries EI14. The organisation `architecture.md` gateway unit table lists `eos-workflowd` (owner per OD-9) and `eos-mcpd` (eFlow / eSec) as optional units, "Not started" | No unit, manifest or readiness probe |
| Stage 10 (Operate) | "Optional AI proposes; eFlow and eSec decide the allowed request; the controller independently rechecks"; workflow in Z2, agents in Z3; eFlow listed as "a v0.1.0 host-only dataflow authoring tool"; gap item 20, "no owner for durable gateway workflows" (EI14, EI19, after OD-9) | Host-only authoring; no request path |
| ADR-209 EnviroSense walk-through | "eFlow's existing example flow fits a sensor-to-event pipeline" | Example flows end in console and LED sinks ([`eflow/flows/`](../../eflow/flows/)) |

## Current state

Every execution is a short-lived host process started by a person, CI or an MCP client. There is no scheduler, no concurrency inside eFlow, no network listener and no long-running state beyond the MCP server's stdin loop. `run` and the direct interpreter entry are the only paths that tick a flow; the MCP server cannot reach them (it imports only `validate_document`, [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)).

## Target state (v10.2.1)

- If OD-9 selects eFlow: a durable workflow service in Z2 on the gateway path `eos-apid` to workflow to eSec policy to `eos-deviced` (organisation `architecture.md` §5.1), with durable task ID, checkpoints, cancellation and unknown-result reconciliation (organisation `architecture.md` §5.4 "Agents"). A restart never authorises command replay (organisation `architecture.md`, gateway units).
- ADR-207 verification: "an agent or MCP tool call cannot cause a device command without an eSec decision and a controller check", run as an integration fixture in eFlow and eos `ci.yml` (EI09, EI14, EC14).
- A tag-triggered release lane in an allowlisted `release.yml` (ADR-205 decision 8; ADR-208 decision 4).
- Code generation that walks the same topological order as the interpreter ([`docs/dataflow-design.md`](../dataflow-design.md)) and produces a Z0 artifact.

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-01: no durable workflow execution or gateway unit | No service entry point under [`eflow/`](../../eflow/); OD-9; end-to-end flow stage 10, item 20 | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-06: the ADR-207 integration fixture assigned to eFlow `ci.yml` does not exist yet | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) jobs are `approval`, `workflow-guard`, `changes`, `test`, `server-json`; ADR-207 Verification table | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-09: no release lane | No `release.yml`; no tags | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
