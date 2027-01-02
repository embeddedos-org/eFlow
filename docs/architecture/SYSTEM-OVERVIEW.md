# eFlow: System overview

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Purpose and scope

eFlow is the EmbeddedOS dataflow authoring repository. An embedded application is described as a JSON graph of typed nodes and edges (a "flow"). Today eFlow can:

- validate a flow in two layers: structural rules that follow [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) ([`eflow/cli.py`](../../eflow/cli.py), `validate_structure`) and semantic rules in the interpreter's `load()` ([`eflow/interpreter.py`](../../eflow/interpreter.py));
- simulate a valid flow on the host, deterministically, one tick at a time ([`eflow/interpreter.py`](../../eflow/interpreter.py), `tick` and `run_flow`);
- expose validation to agents through a validate-before-run CLI ([`eflow/cli.py`](../../eflow/cli.py)) and a stdio Model Context Protocol (MCP) server with one read-only tool, `eflow_validate` ([`eflow/mcp_server.py`](../../eflow/mcp_server.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py), [`server.json`](../../server.json)).

In the organisation design, eFlow's target role is "durable task and flow execution, tool orchestration, MCP binding" at layer L8, and generated device code from eFlow is a Z0 artifact (organisation `architecture.md`, ownership table and §5.3). Who owns durable workflow on the gateway is open decision OD-9.

## Out of scope

From the repository's own design ([`docs/dataflow-design.md`](../dataflow-design.md), "Non-goals") and the organisation ownership table:

- a general-purpose visual language; live reprogramming of deployed devices; replacing C for tight control loops;
- running the interpreter on a device: "the interpreter is not meant to ship to one" ([`README.md`](../../README.md), Status);
- owning a physical actuator, or acting as the ebuild compile scheduler (organisation `architecture.md`, "Must not own");
- direct paths from a workflow, agent or MCP tool to a HAL or actuator (ADR-207 decision 2).

Not implemented at `1a40d20` (stated in [`README.md`](../../README.md) "Not implemented yet"): target code generation, visual editors (planned inside EoStudio), any on-device runtime, a package manifest.

## Context diagram

Current state. Solid arrows exist in code or CI; dashed arrows are named in documents only.

```mermaid
flowchart LR
  DEV["Developer or CI runner"] -->|"python -m eflow validate or run"| CLI["eflow CLI (eflow/cli.py)"]
  AGENT["MCP client or agent host"] -->|"JSON-RPC 2.0 over stdio"| MCP["eflow MCP server (eflow/mcp_server.py)"]
  CLI --> CORE["Validator and interpreter (eflow/interpreter.py)"]
  MCP --> CORE
  FLOWS["Flow JSON files (eflow/flows/)"] --> CLI
  SCHEMA["schema/eflow-flow.schema.json"] -.->|"rules mirrored in code"| CLI
  CI["GitHub Actions ci.yml"] -->|"pytest and smoke runs"| CORE
  ORG[".github reusable workflows"] -->|"approval gate, workflow guard, server.json check"| CI
  EOSTUDIO["EoStudio (visual editors, planned)"] -.->|"planned round-trip"| FLOWS
  CORE -.->|"planned codegen"| EBUILD["ebuild new project layout"]
  CORE -.->|"replay named in docstring"| EOSIM["EoSim"]
```

Target context (v10.2.1), from organisation `architecture.md` §5.1. Nothing in this diagram exists in this repository today.

```mermaid
flowchart LR
  API["eos-apid operator API Z2"] --> WF["Durable workflow Z2: eFlow or new owner (OD-9)"]
  AGT["Agents or MCP Z3"] -->|"proposal only"| WF
  WF --> POL["eos-trustd: eSec policy Z1"]
  POL -->|"scoped decision"| WF
  WF --> DEVD["eos-deviced Z2"]
  DEVD -->|"validated request"| RX["Device receiver and controller Z0"]
  GEN["eFlow-generated device code (Z0 artifact)"] -.-> RX
```

## Deployment and build targets

| Target | Current state | Evidence |
| --- | --- | --- |
| Host, Python 3.10 to 3.12 | Run from a checkout; standard library only at runtime | [`README.md`](../../README.md) Quick start; [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) test matrix `["3.10", "3.11", "3.12"]` |
| MCP registry entry | Manifest only; name `io.github.embeddedos-org/eflow`, version 0.1.0 | [`server.json`](../../server.json) |
| Python package or wheel | None; no `pyproject.toml` or `setup.py` | [`README.md`](../../README.md) ("There is no package manifest yet") |
| Device firmware | None | [`README.md`](../../README.md) ("Nothing in this repository runs on a device") |
| Gateway service unit | None | No unit file or service entry point in the tree |
| Agent skill | Markdown skill, loaded by an agent host from the checkout | [`skills/eflow-validate/SKILL.md`](../../skills/eflow-validate/SKILL.md) |

## Current state

- The code is 4 Python modules plus package files under [`eflow/`](../../eflow/): `interpreter.py`, `cli.py`, `mcp_server.py`, `mcp_tools.py`, `__init__.py` (version `0.1.0`) and `__main__.py`.
- Six node types are registered in `REGISTRY` in [`eflow/interpreter.py`](../../eflow/interpreter.py); `sensor.tmp117` is simulated as a sine wave and actuator and console nodes write to an in-memory log.
- Two example flows: [`eflow/flows/temp_monitor.json`](../../eflow/flows/temp_monitor.json) and [`eflow/flows/fan_control.json`](../../eflow/flows/fan_control.json).
- Seven pytest modules (82 collected tests) under [`tests/`](../../tests/) run in CI ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), job `test`).
- An agent skill documents the validate discipline: [`skills/eflow-validate/SKILL.md`](../../skills/eflow-validate/SKILL.md).
- The source-controlled wiki pages in [`docs/wiki/`](../wiki/Home.md) predate the prototype; [`README.md`](../../README.md) says so.

## Target state (v10.2.1)

- **Current role narrowed to host authoring** (ADR-207 ratification table, eFlow row; adoption map). This set records the host-only role as current state.
- **Durable task execution at L8, Z2**, only if OD-9 selects eFlow (OD-9 option A). Under option B eFlow stays an authoring and code-generation tool. EI14 carries the agent containment work; end-to-end flow stage 10, item 20, records the missing owner.
- **EC14 producer**: agent manifest, task budget and retrieval policy, with eVera, eDB and eSyncBridge-Agents (contract index).
- **Catalog and register placement**: implementation home of the "Durable workflow" cluster and co-home of "Agent/MCP" (with eVera) and "Context fabric" (with eDB and eSec) in the component catalog; owner or co-owner of 20 capability register entries, all `planned_unverified` (E03, E05, E10, G11, I14, J10, K08, K09, S2-06, S2-17, S2-25, S2-43, S2-44, AO01, AO02, AO04, AO06, AO07, V1018, V1019). Their status per entry is in the [README traceability table](README.md#design-flow-traceability). No catalog cluster or register entry covers what the repository implements today (EF-GAP-18).
- **Receives agent code from eAI** under EI20 (ADR-207 decision 4).
- **MCP binding**: `eos-mcpd` (optional) is owned by eFlow and eSec at the Z3 boundary (organisation `architecture.md`, gateway unit table, EI14).
- **Generated device code is a Z0 artifact** (organisation `architecture.md` §5.3) and must stay subject to the controller's own checks (ADR-207 decision 2).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-01: no durable task execution; the only executor is the tick simulator | [`eflow/interpreter.py`](../../eflow/interpreter.py) `run_flow`; organisation `architecture.md` L8 row; OD-9 | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| EF-GAP-03: target code generation (the Z0 artifact) is not implemented and no backlog item owns it | [`README.md`](../../README.md) "Not implemented yet"; [`docs/dataflow-design.md`](../dataflow-design.md) "Codegen contract (target)" | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
| EF-GAP-16: no contract row for the flow document exchanged with EoStudio, and no EoStudio or EoSim integration in the tree | [`docs/dataflow-design.md`](../dataflow-design.md) goal 3; [`eflow/interpreter.py`](../../eflow/interpreter.py) module docstring names EoSim replay; contract index has no flow-document row | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); EI29 ([embeddedos-stack#71](https://github.com/embeddedos-org/embeddedos-stack/issues/71)) |
| EF-GAP-14: "visual dataflow authoring" wording in the MCP registry description, the package docstring and `AGENTS.md` describes a capability this repository does not contain; not verified | [`server.json`](../../server.json) `description`; [`eflow/__init__.py`](../../eflow/__init__.py) line 1; [`AGENTS.md`](../../AGENTS.md) line 3; [`README.md`](../../README.md) lists visual editors as "Not implemented yet" | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); related EI16 ([.github#57](https://github.com/embeddedos-org/.github/issues/57)) |
| EF-GAP-15: wiki sources and `llms.txt` describe an earlier state (no build inputs, no tests, "draft, pre-implementation") | [`docs/wiki/Development.md`](../wiki/Development.md) "Tests found": "None found"; [`llms.txt`](../../llms.txt) heading "The dataflow model (draft, pre-implementation)"; [`tests/`](../../tests/) exists | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32) |
