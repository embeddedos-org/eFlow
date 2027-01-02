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

`run_command` validates with `validate_document()` and then calls `run_flow()`, which calls `load()` again, so the semantic layer runs twice per `run` ([`eflow/cli.py`](../../eflow/cli.py), [`eflow/interpreter.py`](../../eflow/interpreter.py)). A `--ticks` value of 0 or less passes validation and is rejected by `run_flow()` with a `FlowError`, which `run_command` turns into exit 2 (tested by `TestCliTicksValidation` in [`tests/test_run_negative_ticks.py`](../../tests/test_run_negative_ticks.py)).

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

### Job details

| Job | Trigger and condition (`if:`) | Steps or called workflow | Timeout |
| --- | --- | --- | --- |
| `approval` | Every event except a `pull_request_review` that is not an approval; permissions `contents: read`, `pull-requests: read` | organisation `reusable-approval-gate.yml`; output `approved` | Default |
| `workflow-guard` | Every run | organisation `reusable-workflow-guard.yml` | Default |
| `changes` | `needs.approval.outputs.approved == 'true'` | `actions/checkout` (`fetch-depth: 0`, `persist-credentials: false`); a bash step computes the diff range (`HEAD^1..HEAD` for pull requests, `before..GITHUB_SHA` for pushes, all paths for manual runs or a push without a usable `before`) and sets `server_json` when `server.json`, `eflow/__init__.py` or `ci.yml` changed | 5 minutes |
| `test` | Approved, and for pull requests only when the base is `master` or `main`; matrix `3.10`, `3.11`, `3.12`, `fail-fast: false` | `pip install pytest`; `python -m pytest tests/ -v --tb=short`; `python -m eflow.interpreter eflow/flows/temp_monitor.json --ticks 5`; the same for `fan_control.json` | Default |
| `server-json` | Approved, `server_json == 'true'`, and a pull request, an approving review, or a push to `refs/heads/master` | organisation `reusable-server-json.yml` with `server_json_path: server.json`, `expected_version: "0.1.0"` | Default |
| `policy` (`pr-policy.yml`) | `pull_request` `opened`, `edited`, `reopened`, `synchronize`; concurrency `linked-issue-<PR number>` with cancel-in-progress | `linked-issue-policy.yml@9c70a24...` with `policy_ref` at the same SHA | Default |

The `CI` workflow's concurrency group is keyed on the pull request number or ref, with a separate group for non-approving reviews so they never cancel a running CI run; runs are cancelled in progress for every event except `push` ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), `concurrency`).

Observed results, recorded for orientation only (they are not ADR-208 receipts): the GitHub Actions `CI` run for the push of `1a40d20` to `master` (created 2026-12-15T01:15:46Z) concluded "success" (re-checked with `gh run list --commit` on 2026-12-16); a local run of `python -m pytest tests/` on Python 3.12 with pytest 9.2.0 at `1a40d20` reported 82 passed on 2026-12-16. This set makes no test-coverage claim.

## Place in the build DAG (diagram 05)

`diagrams/05-build-dag.mmd` has no eFlow node. Today eFlow has no build step at all (pure Python, no package manifest, [`README.md`](../../README.md)), so it reaches the DAG only as a tool whose tests run in CI. The planned code generator ([`docs/dataflow-design.md`](../dataflow-design.md), "Codegen contract (target)") would emit C sources in the `ebuild new` project shape, which would enter the DAG as an input to `FW` ("Firmware native build") and be checked under `VERIFY`. The design does not draw that edge (EF-GAP-18).

```mermaid
flowchart LR
  RES["RES: resolve project, target, lock"] --> ENV["ENV: pinned host, tools, SDK"]
  ENV --> FW["FW: firmware native build"]
  FLOW["eFlow flow document (target input, not in diagram 05)"] -.->|"planned codegen, not built"| GEN["eFlow generated C sources: Z0 artifact"]
  GEN -.-> FW
  FW --> VERIFY["VERIFY: declared test suites"]
  VERIFY --> REL["REL: release candidate, SBOM, provenance"]
```

## Update and feedback loop (diagram 07)

| Node in `diagrams/07-update-feedback.mmd` | eFlow today | Evidence |
| --- | --- | --- |
| `INC` and `ISSUE`: incident or requirement, triage and issue | Issues are required before pull requests; the linked-issue policy checks the closing keyword | [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml); [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md) |
| `PLAN` | Not applicable: no lock or plan file in this repository | none |
| `TEST`: build, affected tests and evidence in allowlisted workflows | Tests run in the allowlisted `ci.yml`; "affected" selection exists only for the `server-json` job; no evidence records | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) |
| `APPROVE`: approving review and release signature | Approving review gates pull-request CI; no release signature | `ci.yml` job `approval` |
| `STAGE` to `COMMIT` and `REC` | Not applicable: nothing is deployed or installed | none |

## Qualification lanes (diagram 08)

| Lane node in `diagrams/08-qualification-lanes.mmd` | Why it applies to eFlow | Current state |
| --- | --- | --- |
| `E0` (G0: inventory, contracts, ownership, EI15, EI16) | eFlow's claims (EF-GAP-14), owners (EF-GAP-13) and contract rows (EI29) are G0 inputs | Open; see the Gaps tables |
| `REL` (EI06, independent tools release) | The independent-tool release pattern is the closest fit for eFlow's minimum path; eFlow is listed in EI27, not EI06 | No release lane |
| `E5` (G9: profile expansion) | EI14 (agents, durable tasks, MCP adapters) and register entries I14, J10, K08, K09, AO01 to AO07 are G9 | Not started |
| `G5` (AI profile only) | V1019 is gated G5 and G9; only if the AI profile is selected | Not started |

## Place in the end-to-end flow

| Stage (end-to-end flow) | What the design says about eFlow | Current state |
| --- | --- | --- |
| Stage 4 (Native build) | Native tools through ebuild adapters | No build step; pure Python run from a checkout |
| Stage 5 (Verification) and stage 7 (Release) | Evidence runs only in allowlisted workflows; tool releases use one tag-triggered `release.yml` (minimum path, "Independent tool or component") | Tests run in `ci.yml`; no release lane |
| Stage 12 (Feedback and change) | Issue, triage, ADR, revised plan | Linked-issue policy on every pull request ([`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml)) |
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

Target sequence (v10.2.1), from flow F13, flow F07 and flow F08 and organisation `architecture.md` §5.1. Not built; applies only if OD-9 selects eFlow.

```mermaid
sequenceDiagram
  participant AG as Agent or MCP adapter Z3
  participant WF as Durable workflow Z2
  participant TR as eos-trustd Z1
  participant DV as eos-deviced Z2
  participant RX as Device receiver Z0
  AG->>WF: proposal (flow F13: task, tool schema, budget, caller identity)
  WF->>WF: checkpoint task state
  WF->>TR: authorize exact args and expected state (flow F07)
  TR-->>WF: scoped decision or deny
  WF->>DV: request with current decision (flow F08)
  DV->>RX: validated request (flow F09)
  RX-->>DV: correlated result or outcome_unknown (flow F10)
  DV-->>WF: result, and an unknown outcome is reconciled, never replayed
```

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-01: no durable workflow execution or gateway unit | No service entry point under [`eflow/`](../../eflow/); OD-9; end-to-end flow stage 10, item 20 | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-06: the ADR-207 integration fixture assigned to eFlow `ci.yml` does not exist yet | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) jobs are `approval`, `workflow-guard`, `changes`, `test`, `server-json`; ADR-207 Verification table | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-09: no release lane | No `release.yml`; no tags | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); EI27 ([.github#60](https://github.com/embeddedos-org/.github/issues/60)) |
| EF-GAP-18 (execution view): the planned code generator has no node or edge in the build DAG (diagram 05) | `diagrams/05-build-dag.mmd`; [`docs/dataflow-design.md`](../dataflow-design.md) | tracked in [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
