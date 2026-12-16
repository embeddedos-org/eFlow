# eFlow: Dependency graph

- Status: Proposed
- Last verified against: master at 1a40d20
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Build and runtime dependencies

The values below are copied from the files that declare them. "Not pinned" means the file names no version.

| Dependency | Kind | Version as declared | Where declared |
| --- | --- | --- | --- |
| CPython | Runtime | 3.10, 3.11, 3.12 in CI; "Python 3.10 or newer" in docs | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) test matrix; [`README.md`](../../README.md) |
| Python standard library (`argparse`, `json`, `math`, `re`, `sys`, `warnings`, `collections`, `dataclasses`, `pathlib`, `typing`) | Runtime | Ships with CPython | imports in [`eflow/interpreter.py`](../../eflow/interpreter.py), [`eflow/cli.py`](../../eflow/cli.py), [`eflow/mcp_server.py`](../../eflow/mcp_server.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) |
| pytest | Test | Not pinned (`pip install pytest`); the local re-verification for this set used pytest 9.2.0 | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `test` |
| `actions/checkout` | CI | Reference as written in the workflow file | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) jobs `changes` and `test` |
| `actions/setup-python` | CI | Reference as written in the workflow file | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `test` |
| `reusable-approval-gate.yml` | CI (organisation) | Organisation reusable workflow | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `approval` |
| `reusable-workflow-guard.yml` | CI (organisation) | Organisation reusable workflow | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `workflow-guard` |
| `reusable-server-json.yml` | CI (organisation) | Organisation reusable workflow; input `expected_version: "0.1.0"` | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) job `server-json` |
| `linked-issue-policy.yml` | CI (organisation) | `@9c70a2440f2cfca5551523fc0a18d7e77bf31ab3` | [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml) |
| `linked-issue-policy.yml` input `policy_ref` | CI (organisation) | `9c70a2440f2cfca5551523fc0a18d7e77bf31ab3` (same SHA as the `uses:` pin) | [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml) |
| MCP protocol revision | Runtime (wire protocol) | `PROTOCOL_VERSION = "2026-07-28"` | [`eflow/mcp_server.py`](../../eflow/mcp_server.py) |
| JSON Schema dialect | Documentation | draft-07 (`$schema`) | [`schema/eflow-flow.schema.json`](../../schema/eflow-flow.schema.json) |

Target: every action and reusable-workflow reference is pinned by full commit SHA, as the organisation release rules require of every component lane (EB:B13 states the rule for ebuild; EI27 applies the release rules to independent components).

### Per-module imports

| Module | Standard-library imports | eFlow imports |
| --- | --- | --- |
| [`eflow/interpreter.py`](../../eflow/interpreter.py) | `json`, `math`, `sys`, `warnings`, `collections.deque`, `dataclasses`, `typing`; `argparse` inside `main` | none |
| [`eflow/cli.py`](../../eflow/cli.py) | `argparse`, `json`, `re`, `sys`, `warnings`, `pathlib`, `typing` | `interpreter` (`FLOW_VERSION`, `FlowError`, `load`, `run_flow`) |
| [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py) | `typing` | `cli` (`validate_document`) |
| [`eflow/mcp_server.py`](../../eflow/mcp_server.py) | `json`, `sys`, `typing` | `mcp_tools` (`TOOL_DEFINITION`, `eflow_validate`) |
| [`eflow/__main__.py`](../../eflow/__main__.py) | none | `cli` (`main`) |
| [`tests/`](../../tests/) | `io`, `json`, `math`, `os`, `pathlib`, `re`, `subprocess`, `sys` | all four modules; `pytest` |

The import graph is a chain with no cycle: `mcp_server` to `mcp_tools` to `cli` to `interpreter`. All four modules use `from __future__ import annotations`; no module enforces a minimum Python version at run time, so the "3.10 or newer" floor comes from [`README.md`](../../README.md) and the CI matrix only.

### Vendored components

None. The tree has no third-party source, submodule or copied library (`git ls-files` at `1a40d20`, 45 files).

There is no package manifest, lock file or build system ([`README.md`](../../README.md): "There is no package manifest yet"). The `jsonschema` package is deliberately not used; the schema rules are implemented in [`eflow/cli.py`](../../eflow/cli.py) (module docstring).

### Version strings

The version `0.1.0` is written in four places: `__version__` in [`eflow/__init__.py`](../../eflow/__init__.py), `SERVER_VERSION` in [`eflow/mcp_server.py`](../../eflow/mcp_server.py), `version` in [`server.json`](../../server.json) and `expected_version` in [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml). The `server-json` job compares `server.json` with the `expected_version` literal; the comment in `ci.yml` asks maintainers to bump both together.

## Organisation repositories consumed and consuming

| Repository | Direction | Relationship today | Evidence | Target |
| --- | --- | --- | --- | --- |
| `.github` | Consumed | Reusable CI workflows; workflow allowlist | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [`.github/workflows/pr-policy.yml`](../../.github/workflows/pr-policy.yml), [`AGENTS.md`](../../AGENTS.md) | Unchanged |
| EoStudio | Consuming (planned) | None in code; visual editors are planned there | [`README.md`](../../README.md), [`docs/dataflow-design.md`](../dataflow-design.md) goal 3 | Round-trip on the flow document; no contract row yet |
| ebuild | Consuming (planned) | None in code; codegen target is the `ebuild new` project shape | [`docs/dataflow-design.md`](../dataflow-design.md) goal 2 | ebuild task execution stays separate from eFlow application tasks (organisation `architecture.md` §5.3) |
| EoSim | Consuming (named) | None in code; the interpreter docstring names EoSim replay; the MCP server follows "the EoSim server idiom" | [`eflow/interpreter.py`](../../eflow/interpreter.py), [`eflow/mcp_server.py`](../../eflow/mcp_server.py) module docstrings | Not specified by the organisation design |
| eAI | Consumed (target) | None | none | Agent code moves to eFlow (EI20, ADR-207 decision 4) |
| eSec | Consumed (target) | None | none | Policy decisions for workflow requests; co-owner of `eos-mcpd` (organisation `architecture.md` §5.1, gateway unit table) |
| eDB | Consumed (target) | None | none | Task storage, outbox and governed context (OD-9 evidence; EC14 co-producer) |
| eVera | Peer (target) | None | none | EC14 co-producer; EI14 co-owner |
| eSyncBridge-Agents | Peer (target) | None | none | EC14 co-producer; co-owner of register AO07 (MCP and external agent adapters) and K08 (notification); enterprise connectors send flow F26 to the workflow unit |
| eos | Consuming (target) | None | none | Runs generated Z0 code; `eos-deviced` receives workflow requests (organisation `architecture.md` §5.1) |
| embeddedos-stack | Consuming (target) | None; eFlow is not in a profile | none | Profile admission (ADR-207 decision 9) |

## Dependency diagram

Current state. Solid edges exist in files at `1a40d20`; dashed edges are named in documents only.

```mermaid
flowchart LR
  subgraph EFLOW["eFlow (this repository)"]
    PKG["eflow package"]
  end
  PY["CPython 3.10 to 3.12 stdlib"] --> PKG
  PYT["pytest (not pinned)"] -->|"tests only"| PKG
  GH[".github reusable workflows"] -->|"CI"| EFLOW
  ACT["actions/checkout, actions/setup-python"] -->|"CI"| EFLOW
  EFLOW -.->|"planned editors"| EOSTUDIO["EoStudio"]
  EFLOW -.->|"planned codegen target"| EBUILD["ebuild new layout"]
  EFLOW -.->|"named in docstring"| EOSIM["EoSim"]
  EAI["eAI agent code (EI20)"] -.->|"target move"| EFLOW
  EFLOW -.->|"target: policy requests"| ESEC["eSec"]
  EFLOW -.->|"target: task state"| EDB["eDB"]
```

## Licence notes

- eFlow: MIT, "Copyright (c) 2024-2026 EmbeddedOS (EoS) Research Foundation" ([`LICENSE`](../../LICENSE)); source files carry `SPDX-License-Identifier: MIT` ([`eflow/interpreter.py`](../../eflow/interpreter.py), [`eflow/cli.py`](../../eflow/cli.py), [`eflow/mcp_server.py`](../../eflow/mcp_server.py), [`eflow/mcp_tools.py`](../../eflow/mcp_tools.py)).
- Runtime third-party code: none (standard library only).
- pytest (test only) is distributed under the MIT licence upstream; it is not vendored.
- No licence scan or SBOM is produced in CI ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)).

## Current state

eFlow has no third-party runtime dependency and no dependency on any other organisation repository at runtime. All organisation coupling today is in CI. The planned couplings (EoStudio, ebuild, EoSim) exist only as text in [`README.md`](../../README.md), [`docs/dataflow-design.md`](../dataflow-design.md) and module docstrings.

## Target state (v10.2.1)

- **Component release (EC07)**: "each producer repository" publishes component releases that embeddedos-stack and ebuild consume (contract index). eFlow has none yet.
- **Release lanes**: releases run only through allowlisted workflow files (`release.yml` is on the allowlist named in [`AGENTS.md`](../../AGENTS.md)); signing identities are not available to pull-request CI (ADR-205 decision 8).
- **Evidence floor for Alpha** (proposed): build and host tests in required CI jobs, a complete architecture set and a working release path (ADR-208 decision 4).
- **Runtime neighbours** if OD-9 selects eFlow: eSec (policy), eDB (task state, outbox), `eos-apid` and `eos-deviced` (organisation `architecture.md` §5.1).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EF-GAP-09: no release path (no `release.yml`, no tag, no GitHub release, no package manifest) | `.github/workflows/` holds only [`ci.yml`](../../.github/workflows/ci.yml) and [`pr-policy.yml`](../../.github/workflows/pr-policy.yml); `git tag` is empty at `1a40d20`; [`README.md`](../../README.md); ADR-208 decision 4 Alpha floor | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); EI27 ([.github#60](https://github.com/embeddedos-org/.github/issues/60)) |
| EF-GAP-12: the version is written in four places and CI compares only `server.json` with a literal in `ci.yml` | [`eflow/__init__.py`](../../eflow/__init__.py), [`eflow/mcp_server.py`](../../eflow/mcp_server.py), [`server.json`](../../server.json), [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); EI27 single version source ([.github#60](https://github.com/embeddedos-org/.github/issues/60)) |
| EF-GAP-16: EoStudio, ebuild and EoSim couplings are named but have no contract, pin or test | [`docs/dataflow-design.md`](../dataflow-design.md); [`eflow/interpreter.py`](../../eflow/interpreter.py) docstring; contract index | [eFlow#32](https://github.com/embeddedos-org/eFlow/issues/32); EI29 ([embeddedos-stack#71](https://github.com/embeddedos-org/embeddedos-stack/issues/71)) |
